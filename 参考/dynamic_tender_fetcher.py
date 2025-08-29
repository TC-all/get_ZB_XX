from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import re
import pandas as pd
from urllib.parse import urljoin
import time
import os
import platform
import requests
import logging
import random
import configparser

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("dynamic_tender_fetcher.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DynamicTenderFetcher:
    def __init__(self, config=None):
        # 如果没有提供配置，加载默认配置文件
        if config is None:
            config = self._load_config()
        
        self.config = config
        self.target_url = config.get('General', 'target_url')
        self.max_pages = config.getint('General', 'max_pages')
        self.output_file = config.get('General', 'output_file')
        self.headless_mode = config.getboolean('Browser', 'headless_mode')
        self.page_load_timeout = config.getint('Browser', 'page_load_timeout')
        self.window_size = config.get('Browser', 'window_size')
        self.request_timeout = config.getint('Requests', 'request_timeout')
        self.min_request_delay = config.getfloat('Requests', 'min_request_delay')
        self.max_request_delay = config.getfloat('Requests', 'max_request_delay')
        
        self.edge_options = self._configure_browser_options()
        self.driver = None
        self.processed_urls = set()
        self.all_tender_info = []
        self.session = requests.Session()
        self.session_id = None
    
    def _load_config(self):
        """加载配置文件"""
        config = configparser.ConfigParser()
        config_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.ini')
        
        if os.path.exists(config_file_path):
            config.read(config_file_path, encoding='utf-8')
            logger.info(f"成功加载配置文件: {config_file_path}")
        else:
            logger.warning(f"配置文件不存在: {config_file_path}")
            # 创建默认配置
            config['General'] = {
                'target_url': 'https://ggzyfw.fujian.gov.cn/business/list',
                'max_pages': '5',
                'output_file': '招标公告信息_动态获取.xlsx'
            }
            config['Browser'] = {
                'headless_mode': 'false',
                'page_load_timeout': '60',
                'window_size': '1920,1080'
            }
            config['Requests'] = {
                'request_timeout': '30',
                'min_request_delay': '2',
                'max_request_delay': '3'
            }
        
        return config
        
    def _configure_browser_options(self):
        """配置Edge浏览器选项以提高兼容性和稳定性"""
        options = Options()
        
        # 基础配置
        options.add_argument("--disable-gpu")
        options.add_argument(f"--window-size={self.window_size}")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--disable-extensions")
        options.add_argument("--remote-allow-origins=*")
        options.add_argument("--disable-popup-blocking")
        
        # 自动化控制配置
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        # 无头模式配置
        if self.headless_mode:
            options.add_argument("--headless")
            options.add_argument("--disable-features=VizDisplayCompositor")
        
        return options
    
    def check_edge_installation(self):
        """检查系统上是否安装了Microsoft Edge浏览器"""
        if platform.system() == "Windows":
            paths = [
                os.path.join(os.environ.get('PROGRAMFILES', r'C:\Program Files'), 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
                os.path.join(os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)'), 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA', r'C:\Users\%USERNAME%\AppData\Local').replace('%USERNAME%', os.environ.get('USERNAME', '')), 'Microsoft', 'Edge', 'Application', 'msedge.exe')
            ]
            
            for path in paths:
                if os.path.exists(path):
                    logger.info(f"在 {path} 找到Edge浏览器")
                    self.edge_options.binary_location = path
                    return True
        
        logger.warning("未找到Edge浏览器安装。Windows系统通常预装了Edge浏览器。")
        return False
    
    def start_browser(self):
        """启动Edge浏览器"""
        logger.info("正在启动Edge浏览器...")
        try:
            self.driver = webdriver.Edge(options=self.edge_options)
            logger.info("Edge浏览器启动成功")
            self.driver.set_page_load_timeout(self.page_load_timeout)
            return True
        except Exception as e:
            logger.error(f"启动Edge浏览器时出错: {str(e)}")
            return False
    
    def fetch_dynamic_page(self, page_num):
        """使用浏览器获取指定页码的动态内容"""
        if not self.driver:
            logger.error("浏览器未启动，无法获取内容")
            return None
        
        try:
            # 处理第一页的特殊情况
            if page_num == 1:
                page_url = f"{self.target_url}?current={page_num}&size=20&type=GCJS&way=0"
                logger.info(f"正在访问页面: {page_url}")
                self.driver.get(page_url)
            else:
                # 对于非第一页，尝试通过点击分页按钮来获取
                logger.info(f"尝试通过点击分页按钮访问第{page_num}页")
                
                try:
                    # 等待分页组件加载完成
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.el-pagination"))
                    )
                    logger.info("分页组件已加载")
                    
                    # 查找页码按钮
                    page_button = self.driver.find_element(By.XPATH, f"//ul[@class='el-pager']/li[@class='number'][text()='{page_num}']")
                    
                    if page_button and not page_button.get_attribute("class").find("active") != -1:
                        # 滚动到分页按钮
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", page_button)
                        time.sleep(1)  # 等待滚动完成
                        
                        # 点击分页按钮
                        page_button.click()
                        logger.info(f"已点击第{page_num}页按钮")
                    else:
                        logger.info(f"第{page_num}页已经是当前页或不存在")
                except Exception as e:
                    logger.warning(f"点击分页按钮失败，尝试使用URL参数: {str(e)}")
                    # 作为备选方案，使用URL参数
                    page_url = f"{self.target_url}?current={page_num}&size=20&type=GCJS&way=0"
                    logger.info(f"尝试通过URL访问页面: {page_url}")
                    self.driver.get(page_url)
            
            # 增加页面加载后的初始等待
            time.sleep(3)
            
            logger.info("等待页面动态内容加载...")
            
            # 等待列表容器加载完成
            try:
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div[class*='list']"))
                )
                logger.info("页面列表容器加载完成")
            except Exception as e:
                logger.warning(f"等待列表容器超时: {str(e)}")
            
            # 增加等待时间确保JavaScript执行完成
            time.sleep(5)
            
            # 尝试等待列表项加载
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div[class*='list-item']"))
                )
                logger.info("页面列表项加载完成")
            except Exception as e:
                logger.warning(f"等待列表项超时: {str(e)}")
            
            # 获取渲染后的完整HTML
            rendered_html = self.driver.page_source
            logger.info(f"成功获取第{page_num}页的动态HTML，长度: {len(rendered_html)} 字符")
            
            # 检查是否获取了列表项
            try:
                list_items = self.driver.find_elements(By.CSS_SELECTOR, "div[class*='list-item']")
                logger.info(f"第{page_num}页找到 {len(list_items)} 个列表项目")
            except Exception as e:
                logger.error(f"检查列表项时出错: {str(e)}")
            
            return rendered_html
            
        except Exception as e:
            logger.error(f"获取第{page_num}页内容时出错: {str(e)}")
            # 仍然尝试获取当前页面的HTML
            try:
                rendered_html = self.driver.page_source
                logger.info(f"尝试获取的HTML长度: {len(rendered_html)} 字符")
                return rendered_html
            except:
                logger.error("无法获取页面HTML")
                return None
    
    def fallback_with_requests(self, page_num):
        """使用requests库作为替代方案"""
        logger.info(f"尝试使用requests库作为替代方案获取第{page_num}页...")
        
        try:
            params = {
                'current': page_num,
                'size': 20,
                'type': 'GCJS',
                'way': '0',
                'keyword': ''
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
                'Accept-Language': 'zh-CN,zh;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Referer': self.target_url,
                'Connection': 'keep-alive'
            }
            
            if self.session_id:
                headers['Cookie'] = f'JSESSIONID={self.session_id}'
            
            response = self.session.get(self.target_url, params=params, headers=headers, timeout=self.request_timeout)
            response.raise_for_status()
            
            if 'JSESSIONID' in response.cookies:
                self.session_id = response.cookies['JSESSIONID']
                logger.info(f"更新会话ID: {self.session_id}")
            
            response.encoding = 'utf-8'
            logger.info(f"使用requests成功获取第{page_num}页内容")
            return response.text
        except Exception as e:
            logger.error(f"使用requests获取第{page_num}页内容时出错: {str(e)}")
            return None
    
    def extract_tender_info(self, html_content):
        """解析HTML内容，提取招标公告信息"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            tender_notices = []
            
            # 遍历所有class为'list-item'的div元素
            for item in soup.find_all('div', class_='list-item'):
                title_a = item.find('a', class_='title')
                if not title_a:
                    continue
                
                # 提取项目名称
                project_name = title_a.get('title', '').strip()
                project_name = re.sub(r'[-（]招标公告）?$', '', project_name).strip()
                project_name = project_name.replace('(', '（').replace(')', '）')
                
                # 提取地区和交易中心信息
                region = '未知地区'
                trading_center = '未知交易中心'
                full_title = title_a.text.strip()
                pattern = r'【(.*?)-(.*?)】'
                match = re.search(pattern, full_title)
                
                if match:
                    region = match.group(1)
                    trading_center = match.group(2)
                
                # 提取发布时间
                time_label = item.find('label', class_='time')
                publish_time = time_label.text.strip() if time_label else ''
                
                # 提取URL链接
                url = title_a.get('href', '')
                if url and not url.startswith(('http://', 'https://')):
                    url = urljoin(self.target_url, url)
                
                # 检查URL是否已经处理过
                if url in self.processed_urls:
                    logger.info(f"发现重复项目: {project_name} (URL: {url})")
                    continue
                
                # 添加到已处理URL集合
                self.processed_urls.add(url)
                
                # 添加到列表
                tender_notices.append({
                    '地区': region,
                    '交易中心': trading_center,
                    '项目名称': project_name,
                    '发布时间': publish_time,
                    'URL': url
                })
            
            return tender_notices
        except Exception as e:
            logger.error(f"解析HTML时出错: {str(e)}")
            return []
    
    def get_pagination_div(self, content):
        """从完整的HTML内容中提取包含招标公告列表的div元素"""
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # 首先尝试查找list-list类的div
            list_div = soup.find('div', class_='list-list')
            
            # 如果找不到，尝试查找Vue分页组件(el-pagination)和列表项
            if not list_div or len(list_div.find_all('div', class_='list-item')) == 0:
                logger.info("尝试查找Vue分页组件和列表项")
                
                # 检查是否存在Vue分页组件
                pagination_div = soup.find('div', class_='el-pagination')
                if pagination_div:
                    logger.info("找到了Vue分页组件")
                    
                    # 查找所有列表项
                    list_items = soup.find_all('div', class_='list-item')
                    if list_items:
                        logger.info(f"找到{len(list_items)}个列表项")
                        # 创建一个包含所有列表项的临时div
                        temp_div = soup.new_tag('div')
                        for item in list_items:
                            temp_div.append(item)
                        return str(temp_div)
            
            # 如果找到了列表div且包含列表项，返回该div
            if list_div:
                if len(list_div.find_all('div', class_='list-item')) > 0:
                    return str(list_div)
                else:
                    logger.warning("找到了列表div但不包含任何招标公告项目")
                    return None
            else:
                logger.warning("未找到包含招标公告列表的div元素")
                alternative_divs = soup.find_all('div', class_=re.compile(r'list|notice'))
                if alternative_divs:
                    logger.info(f"找到{len(alternative_divs)}个可能的替代容器")
                    for alt_div in alternative_divs:
                        if alt_div.find_all('a', class_='title'):
                            logger.info("找到了包含标题链接的替代容器")
                            return str(alt_div)
                return None
        except Exception as e:
            logger.error(f"提取div元素时出错: {str(e)}")
            return None
    
    def save_to_excel(self, output_path='招标公告信息_动态获取.xlsx'):
        """将数据保存到Excel文件，URL列以超链接形式体现"""
        try:
            df = pd.DataFrame(self.all_tender_info)
            
            with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
                # 创建临时DataFrame用于写入Excel
                excel_df = df.copy()
                
                # 转换URL列为超链接格式
                if 'URL' in excel_df.columns:
                    excel_df = excel_df.rename(columns={'URL': '公告'})
                    # 处理URL列，将NaN值替换为空字符串
                    urls = excel_df['公告'].fillna('').tolist()
                
                # 写入Excel，不包含索引列
                excel_df.to_excel(writer, sheet_name='Sheet1', index=False)
                
                # 获取workbook和worksheet对象
                workbook = writer.book
                worksheet = writer.sheets['Sheet1']
                
                # 设置列宽
                worksheet.set_column('A:E', 20)
                
                # 创建超链接
                if 'URL' in df.columns:
                    notice_col_idx = excel_df.columns.get_loc('公告')
                    for row_idx, url in enumerate(urls, start=1):
                        if url:  # 如果URL不为空，添加超链接
                            worksheet.write_url(row_idx, notice_col_idx, url, string="公告")
                        else:
                            # 如果URL为空，写入普通文本"公告"
                            worksheet.write(row_idx, notice_col_idx, "公告")
            
            logger.info(f"已将招标公告信息成功保存到: {output_path}")
            return True
        except Exception as e:
            logger.error(f"保存Excel文件时出错: {str(e)}")
            return False
    
    def fetch_all_pages(self, max_pages=None):
        """获取指定页数的招标公告信息"""
        # 如果没有指定最大页数，使用配置文件中的值
        if max_pages is None:
            max_pages = self.max_pages
            
        # 检查Edge浏览器是否可用
        use_browser = self.check_edge_installation() and self.start_browser()
        
        try:
            if use_browser:
                # 使用浏览器方式，需要保持一个浏览器实例并进行翻页
                # 先获取第一页
                logger.info(f"===== 处理第1页 =====")
                page_content = self.fetch_dynamic_page(1)
                
                if page_content:
                    # 从内容中提取招标公告列表部分
                    list_div_content = self.get_pagination_div(page_content)
                    
                    if list_div_content:
                        tender_info = self.extract_tender_info(list_div_content)
                        if tender_info:
                            logger.info(f"第1页成功提取到{len(tender_info)}条招标公告信息")
                            self.all_tender_info.extend(tender_info)
                        else:
                            logger.warning(f"第1页未提取到任何招标公告信息")
                    else:
                        logger.warning(f"第1页无法提取招标公告列表，尝试直接解析")
                        tender_info = self.extract_tender_info(page_content)
                        if tender_info:
                            logger.info(f"第1页成功提取到{len(tender_info)}条招标公告信息")
                            self.all_tender_info.extend(tender_info)
                else:
                    logger.error(f"第1页无法获取内容")
                
                # 然后处理剩余页面（2到max_pages）
                for page_num in range(2, max_pages + 1):
                    # 添加随机延迟，避免请求过于频繁
                    delay = random.uniform(self.min_request_delay, self.max_request_delay)
                    logger.info(f"等待{delay:.2f}秒后继续处理第{page_num}页...")
                    time.sleep(delay)
                    
                    logger.info(f"===== 处理第{page_num}页 =====")
                    page_content = self.fetch_dynamic_page(page_num)
                    
                    if page_content:
                        # 从内容中提取招标公告列表部分
                        list_div_content = self.get_pagination_div(page_content)
                        
                        if list_div_content:
                            tender_info = self.extract_tender_info(list_div_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                            else:
                                logger.warning(f"第{page_num}页未提取到任何招标公告信息")
                        else:
                            logger.warning(f"第{page_num}页无法提取招标公告列表，尝试直接解析")
                            tender_info = self.extract_tender_info(page_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                    else:
                        logger.error(f"第{page_num}页无法获取内容")
            else:
                # 如果浏览器不可用，使用requests作为备用，为每个页面创建单独的请求
                for page_num in range(1, max_pages + 1):
                    logger.info(f"===== 处理第{page_num}页 =====")
                    page_content = self.fallback_with_requests(page_num)
                    
                    if page_content:
                        # 从内容中提取招标公告列表部分
                        list_div_content = self.get_pagination_div(page_content)
                        
                        if list_div_content:
                            tender_info = self.extract_tender_info(list_div_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                            else:
                                logger.warning(f"第{page_num}页未提取到任何招标公告信息")
                        else:
                            logger.warning(f"第{page_num}页无法提取招标公告列表，尝试直接解析")
                            tender_info = self.extract_tender_info(page_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                    else:
                        logger.error(f"第{page_num}页无法获取内容")
                    
                    # 添加随机延迟，避免请求过于频繁
                    if page_num < max_pages:
                        delay = random.uniform(self.min_request_delay, self.max_request_delay)
                        logger.info(f"等待{delay:.2f}秒后继续...")
                        time.sleep(delay)
            
        finally:
            # 关闭浏览器
            if self.driver:
                logger.info("正在关闭浏览器...")
                self.driver.quit()
        
        # 返回提取的信息数量
        return len(self.all_tender_info)

def main():
    """主函数"""
    print("======================================================")
    print("              动态招标公告获取工具")
    print("======================================================")
    
    # 创建实例
    fetcher = DynamicTenderFetcher()
    
    print(f"当前配置：")
    print(f"- 目标网站: {fetcher.target_url}")
    print(f"- 要获取的页数: {fetcher.max_pages}")
    print(f"- 输出文件: {fetcher.output_file}")
    print(f"- 无头模式: {'开启' if fetcher.headless_mode else '关闭'}")
    print(f"- 页面加载超时: {fetcher.page_load_timeout}秒")
    print(f"- 请求超时: {fetcher.request_timeout}秒")
    print(f"- 请求间隔: {fetcher.min_request_delay}-{fetcher.max_request_delay}秒")
    print("======================================================")
    print("提示：如需修改配置，请编辑config.ini文件。")
    print("======================================================")
    
    # 开始获取数据
    start_time = time.time()
    total_count = fetcher.fetch_all_pages()
    
    # 检查是否提取到了任何招标公告信息
    if not fetcher.all_tender_info:
        print("未提取到任何招标公告信息")
        print("请检查：")
        print("1. URL是否正确且可访问")
        print("2. Edge浏览器是否正确安装")
        print("3. 网络连接是否正常")
        return
    
    # 打印结果统计
    print(f"\n总共成功提取到{total_count}条招标公告信息")
    
    # 保存到Excel
    if fetcher.save_to_excel(fetcher.output_file):
        print(f"已成功保存到{fetcher.output_file}")
        print("数据包含以下字段：地区、交易中心、项目名称、发布时间、URL")
    else:
        print("保存Excel文件失败")
    
    # 打印完成信息
    end_time = time.time()
    print(f"\n解析完成！总共用时: {end_time - start_time:.2f}秒")

if __name__ == "__main__":
    main()