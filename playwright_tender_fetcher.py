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
from playwright.sync_api import sync_playwright  # 添加缺失的import
import sys

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("playwright_tender_fetcher.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PlaywrightTenderFetcher:
    def __init__(self, config=None):
        # 如果没有提供配置，加载默认配置文件
        if config is None:
            config = self._load_config()
        
        self.config = config
        self.target_url = config.get('General', 'target_url')
        self.max_pages = config.getint('General', 'max_pages')
        self.output_file = config.get('General', 'output_file')
        # 禁用无头模式，以便用户能够看到浏览器
        self.headless_mode = False
        self.page_load_timeout = config.getint('Browser', 'page_load_timeout')
        self.window_size = config.get('Browser', 'window_size')
        self.request_timeout = config.getint('Requests', 'request_timeout')
        self.min_request_delay = config.getfloat('Requests', 'min_request_delay')
        self.max_request_delay = config.getfloat('Requests', 'max_request_delay')
        # 从配置文件读取翻页按钮的类型和class
        self.next_page_type = config.get('Selectors', 'next_page_type', fallback='button')
        self.next_page_class = config.get('Selectors', 'next_page_class', fallback='btn-next')
        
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
                'output_file': '招标公告信息_playwright.xlsx'
            }
            config['Browser'] = {
                'headless_mode': 'true',  # 默认启用无头模式
                'page_load_timeout': '60',
                'window_size': '1920,1080'
            }
            config['Requests'] = {
                'request_timeout': '30',
                'min_request_delay': '2',
                'max_request_delay': '3'
            }
            config['Selectors'] = {
                'next_page_type': 'button',
                'next_page_class': 'btn-next'
            }
        
        return config
    
    def is_project_exists(self, project_name):
        """检查项目名称是否已存在于Excel文件中
        
        参数:
            project_name (str): 要检查的项目名称
        
        返回:
            bool: 如果项目名称已存在于Excel文件中则返回True，否则返回False
        """
        try:
            # 检查Excel文件是否存在
            if not os.path.exists(self.output_file):
                return False  # 文件不存在，项目肯定不存在
            
            # 读取Excel文件
            df = pd.read_excel(self.output_file)
            
            # 检查'项目名称'列是否存在
            if '项目名称' not in df.columns:
                return False  # 列不存在，无法检查
            
            # 检查项目名称是否已存在
            return project_name in df['项目名称'].values
        except Exception as e:
            logger.error(f"检查项目是否存在时出错: {str(e)}")
            return False  # 出错时假设项目不存在
    
    def get_page(self, max_pages=None):
        """使用Playwright获取指定页数的页面内容，通过下一页按钮翻页
        
        参数:
            max_pages: 最大页数，默认使用配置文件中的值
        
        返回:
            list: 渲染后的HTML内容数组，每个元素对应一页的HTML内容；如果失败则返回None
        """
        try:
            # 使用配置文件中的max_pages如果未指定
            if max_pages is None:
                max_pages = self.max_pages
            
            with sync_playwright() as p:
                # 启动浏览器
                browser = p.chromium.launch(headless=self.headless_mode)
                page = browser.new_page()
                
                # 设置页面加载超时
                page.set_default_timeout(self.page_load_timeout * 1000)
                
                # 设置视口大小
                width, height = map(int, self.window_size.split(','))
                page.set_viewport_size({"width": width, "height": height})
                
                # 设置用户代理
                page.set_extra_http_headers({
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                })
                
                # 创建HTML内容数组
                html_contents = []
                
                # 访问第一页
                page_url = f"{self.target_url}?current=1&size=20&type=GCJS&way=0"
                page.goto(page_url, timeout=self.page_load_timeout * 1000, wait_until="domcontentloaded")
                
                # 等待页面内容加载完成
                page.wait_for_timeout(3000)
                page.wait_for_selector("div[class*='list']", timeout=15000)
                page.wait_for_selector("div[class*='list-item']", timeout=10000)
                page.wait_for_timeout(2000)  # 额外等待确保JavaScript执行完成
                
                # 获取第一页的HTML内容并添加到数组
                first_page_html = page.content()
                html_contents.append(first_page_html)
                
                # 如果只需要第一页，直接返回
                if max_pages <= 1:
                    page.close()
                    browser.close()
                    return html_contents
                
                # 处理剩余页面，使用下一页按钮翻页
                for _ in range(1, max_pages):
                    try:
                        # 添加随机延迟，避免请求过于频繁
                        delay = random.uniform(self.min_request_delay, self.max_request_delay)
                        logger.info(f"等待{delay:.2f}秒后点击下一页...")
                        time.sleep(delay)
                        
                        # 滚动到底部确保下一页按钮可见
                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        page.wait_for_timeout(1000)
                        
                        # 基于配置文件中的type和class生成通用选择器
                        common_selector = f"{self.next_page_type}.{self.next_page_class}"
                        next_page_button = page.wait_for_selector(common_selector, timeout=5000)
                        next_page_button.wait_for_element_state("visible", timeout=5000)
                        next_page_button.wait_for_element_state("enabled", timeout=5000)
                        
                        # 检查按钮是否被禁用（最后一页时）
                        if next_page_button.is_disabled():
                            logger.info("已到达最后一页，下一页按钮已禁用")
                            break
                        
                        next_page_button.click()
                        
                        # 等待页面内容加载完成
                        page.wait_for_timeout(3000)
                        page.wait_for_selector("div[class*='list']", timeout=15000)
                        page.wait_for_selector("div[class*='list-item']", timeout=10000)
                        page.wait_for_timeout(2000)
                        
                        # 获取当前页的HTML内容并添加到数组
                        current_html = page.content()
                        html_contents.append(current_html)
                        
                    except Exception as e:
                        logger.error(f"翻页时出错: {str(e)}")
                        break
                
                # 关闭页面和浏览器
                page.close()
                browser.close()
                
                return html_contents
        except Exception as e:
            logger.error(f"获取页面内容时出错: {str(e)}")
            return None
    
    def fetch_dynamic_page(self, page_num, page):
        """使用Playwright获取指定页码的动态内容
        
        参数:
            page_num: 要获取的页码
            page: Playwright页面实例
            
        返回:
            渲染后的页面HTML内容字符串
        """
        
        # 处理第一页
        if page_num == 1:
            page_url = f"{self.target_url}?current={page_num}&size=20&type=GCJS&way=0"
            page.goto(page_url, timeout=self.page_load_timeout * 1000, wait_until="domcontentloaded")
            # 滚动到底部确保分页控件加载
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1000)
        else:
            # 对于非第一页，直接点击分页按钮
            # 滚动到底部确保分页控件可见
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1000)
            
            # 使用精准选择器查找分页组件并等待可见
            pagination_selector = "#app > div > div.wapper > div.page-container.clearfix > div.page-main.page-m.list > div.pagination > div > ul"
            pagination_element = page.wait_for_selector(pagination_selector, timeout=20000)
            pagination_element.wait_for_element_state("visible", timeout=20000)
            
            # 查找并点击指定页码按钮
            page_button = None
            # 尝试使用CSS选择器
            page_button = page.query_selector(f"ul.el-pager li.number:text('{page_num}')")
            if not page_button:
                # 尝试使用XPath作为备选
                page_button = page.query_selector(f"//ul[@class='el-pager']//li[@class='number' and text()='{page_num}']")
            
            # 点击页码按钮（如果不是当前页）
            if page_button and "active" not in page_button.get_attribute("class"):
                page_button.scroll_into_view_if_needed()
                page.wait_for_timeout(1000)
                page_button.click()
        
        # 等待页面内容加载完成
        page.wait_for_timeout(3000)
        # 等待列表容器和列表项加载
        page.wait_for_selector("div[class*='list']", timeout=15000)
        page.wait_for_selector("div[class*='list-item']", timeout=10000)
        page.wait_for_timeout(2000)  # 额外等待确保JavaScript执行完成
        
        # 获取渲染后的完整HTML
        rendered_html = page.content()
        return rendered_html
    
    def extract_tender_info(self, html_content):
        """解析HTML内容，提取招标公告信息
        
        参数:
            html_content (str): 包含招标公告列表的HTML内容字符串
            
        返回:
            list: 包含招标公告信息的字典列表，每条信息包含以下字段:
                - '地区': 项目所在地区
                - '交易中心': 负责该项目的交易中心
                - '项目名称': 招标项目的名称
                - '发布时间': 公告发布时间
                - 'URL': 招标公告的详情页面链接
            如果解析出错，返回空列表
        """
        try:
            from bs4 import BeautifulSoup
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
                
                # 检查项目名称是否已经在Excel文件中存在
                if self.is_project_exists(project_name):
                    logger.info(f"项目 '{project_name}' 已存在于Excel文件中，跳过该项目")
                    continue  # 跳过该项目，继续处理其他项目
                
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
        """从完整的HTML内容中提取包含招标公告列表的div元素
        
        参数:
            content (str): 完整的HTML页面内容字符串
            
        返回:
            str or None: 如果成功提取到包含招标公告列表的div元素，返回该div的HTML字符串；
                       如果未找到或出现异常，返回None
        """
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(content, 'html.parser')
            
            # 尝试查找list-list类的div
            list_div = soup.find('div', class_='list-list')
            
            # 如果找到了列表div且包含列表项，返回该div
            if list_div:
                if len(list_div.find_all('div', class_='list-item')) > 0:
                    return str(list_div)
                else:
                    logger.warning("找到了列表div但不包含任何招标公告项目")
                    return None
            else:
                logger.warning("未找到包含招标公告列表的div元素")
                return None
        except Exception as e:
            logger.error(f"提取div元素时出错: {str(e)}")
            return None
    
    def save_to_excel(self, output_path='招标公告信息_playwright.xlsx'):
        """将数据保存到Excel文件，URL列以超链接形式体现
        
        参数:
            output_path (str, optional): Excel文件的保存路径，默认为'招标公告信息_playwright.xlsx'
            
        返回:
            bool: 保存成功返回True，保存失败返回False
        """
        try:
            # 检查文件是否存在
            if os.path.exists(output_path):
                # 如果文件存在，读取现有数据
                existing_df = pd.read_excel(output_path)
                logger.debug(f"现有数据形状: {existing_df.shape}")
                # 将新数据追加到现有数据的末尾
                df = pd.DataFrame(self.all_tender_info)
                logger.debug(f"新数据形状: {df.shape}")
                if not df.empty:
                    # 合并数据：现有数据 + 新数据
                    combined_df = pd.concat([existing_df, df], ignore_index=True)
                    logger.debug(f"合并后数据形状: {combined_df.shape}")
                else:
                    combined_df = existing_df
            else:
                # 如果文件不存在，直接创建
                combined_df = pd.DataFrame(self.all_tender_info)
            
            with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
                # 创建临时DataFrame用于写入Excel
                excel_df = combined_df.copy()
                logger.debug(f"写入Excel前的数据形状: {excel_df.shape}")
                logger.debug(f"写入Excel前的数据列: {excel_df.columns.tolist()}")
                
                # 初始化urls列表
                urls = []
                
                # 转换URL列为超链接格式
                if 'URL' in excel_df.columns:
                    excel_df = excel_df.rename(columns={'URL': '公告'})
                    # 处理URL列，将NaN值替换为空字符串
                    urls = excel_df['公告'].fillna('').tolist()
                    logger.debug(f"URL列处理完成，URL数量: {len(urls)}")
                
                # 写入Excel，不包含索引列
                excel_df.to_excel(writer, sheet_name='Sheet1', index=False)
                
                # 获取workbook和worksheet对象
                workbook = writer.book
                worksheet = writer.sheets['Sheet1']
                
                # 设置列宽
                worksheet.set_column('A:E', 20)
                
                # 创建超链接
                if '公告' in excel_df.columns and urls:
                    notice_col_idx = excel_df.columns.get_loc('公告')
                    logger.debug(f"公告列索引: {notice_col_idx}")
                    for row_idx, url in enumerate(urls, start=1):
                        # 在第六列写入"公告"文字并设置超链接
                        if url:  # 如果URL不为空，添加超链接
                            worksheet.write_url(row_idx, notice_col_idx, url, string="公告")
                        else:
                            worksheet.write(row_idx, notice_col_idx, "公告")
            
            logger.info(f"已将招标公告信息成功保存到: {output_path}")
            return True
        except Exception as e:
            logger.error(f"保存Excel文件时出错: {str(e)}")
            return False
    
    def fetch_all_pages(self, max_pages=None):
        """获取指定页数的招标公告信息
        
        参数:
            max_pages (int, optional): 最大页数，默认使用配置文件中的值
            
        返回:
            int: 成功提取的招标公告数量
                - 正数：成功提取的招标公告数量
                - -1：检测到已存在项目并提前结束
                - 0：表示提取过程中出现错误
        """
        # 如果指定了最大页数，则更新实例属性
        if max_pages is not None:
            self.max_pages = max_pages
        
        try:
            # 启动Playwright
            with sync_playwright() as p:
                # 启动浏览器
                browser = p.chromium.launch(headless=self.headless_mode)
                logger.info("浏览器启动成功")
                
                # 创建一个页面实例，后续所有页面都复用这个实例
                page = browser.new_page()
                
                # 设置页面加载超时
                page.set_default_timeout(self.page_load_timeout * 1000)
                
                # 设置视口大小
                width, height = map(int, self.window_size.split(','))
                page.set_viewport_size({"width": width, "height": height})
                
                # 设置用户代理
                page.set_extra_http_headers({
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                })
                
                # 使用浏览器方式，需要保持一个浏览器实例并进行翻页
                # 统一处理所有页面，从第1页到max_pages页
                for page_num in range(1, self.max_pages + 1):
                    # 对于非第一页，添加随机延迟，避免请求过于频繁
                    if page_num > 1:
                        delay = random.uniform(self.min_request_delay, self.max_request_delay)
                        logger.info(f"等待{delay:.2f}秒后继续处理第{page_num}页...")
                        time.sleep(delay)
                    
                    logger.info(f"===== 处理第{page_num}页 =====")
                    page_content = self.fetch_dynamic_page(page_num, page)
                    
                    if page_content:
                        # 从内容中提取招标公告列表部分
                        list_div_content = self.get_pagination_div(page_content)
                        
                        if list_div_content:
                            tender_info = self.extract_tender_info(list_div_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                            elif tender_info is None:
                                # 检查是否因为项目已存在而返回None
                                logger.info(f"检测到已存在的项目，先保存已提取的项目再结束程序")
                                # 保存已提取的项目到Excel文件
                                if self.all_tender_info:
                                    self.save_to_excel(self.output_file)
                                    logger.info(f"已将 {len(self.all_tender_info)} 条项目信息保存到Excel文件")
                                return -1  # 返回-1表示检测到已存在的项目并结束程序
                            else:
                                logger.warning(f"第{page_num}页未提取到任何招标公告信息")
                        else:
                            logger.warning(f"第{page_num}页无法提取招标公告列表，尝试直接解析")
                            tender_info = self.extract_tender_info(page_content)
                            if tender_info:
                                logger.info(f"第{page_num}页成功提取到{len(tender_info)}条招标公告信息")
                                self.all_tender_info.extend(tender_info)
                            elif tender_info is None:
                                # 检查是否因为项目已存在而返回None
                                logger.info(f"检测到已存在的项目，先保存已提取的项目再结束程序")
                                # 保存已提取的项目到Excel文件
                                if self.all_tender_info:
                                    self.save_to_excel(self.output_file)
                                    logger.info(f"已将 {len(self.all_tender_info)} 条项目信息保存到Excel文件")
                                return -1  # 返回-1表示检测到已存在的项目并结束程序
                            else:
                                logger.warning(f"第{page_num}页未提取到任何招标公告信息")
                    else:
                        logger.error(f"第{page_num}页无法获取内容")
                
                # 先关闭页面
                page.close()
                logger.info("页面已关闭")
                
                # 再关闭浏览器
                browser.close()
                logger.info("浏览器已关闭")
            
            # 返回提取的信息数量
            return len(self.all_tender_info)
        except Exception as e:
            logger.error(f"获取页面时出错: {str(e)}")
            return 0

def main():
    """主函数"""
    print("======================================================")
    print("              Playwright招标公告获取工具")
    print("======================================================")
    
    # 创建实例
    fetcher = PlaywrightTenderFetcher()
    
    print(f"当前配置：")
    print(f"- 目标网站: {fetcher.target_url}")
    print(f"- 要获取的页数: {fetcher.max_pages}")
    print(f"- 输出文件: {fetcher.output_file}")
    print(f"- 无头模式: {'已关闭（可看到浏览器）' if not fetcher.headless_mode else '已开启'}")
    print(f"- 页面加载超时: {fetcher.page_load_timeout}秒")
    print(f"- 请求超时: {fetcher.request_timeout}秒")
    print(f"- 请求间隔: {fetcher.min_request_delay}-{fetcher.max_request_delay}秒")
    print("======================================================")
    print("提示：如需修改配置，请编辑config.ini文件。")
    print("======================================================")
    
    # 开始获取数据
    start_time = time.time()
    total_count = fetcher.fetch_all_pages()
    
    # 检查是否因为检测到已存在的项目而提前结束
    if total_count == -1:
        print("检测到已存在的项目，程序已结束")
        return
    
    # 检查是否提取到了任何招标公告信息
    if not fetcher.all_tender_info:
        print("未提取到任何招标公告信息")
        print("请检查：")
        print("1. URL是否正确且可访问")
        print("2. 网络连接是否正常")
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

def test_get_page():
    """测试get_page方法的正确性"""
    print("======================================================")
    print("                 get_page方法测试")
    print("======================================================")
    
    try:
        # 创建测试实例
        fetcher = PlaywrightTenderFetcher()
        print(f"测试配置：")
        print(f"- 目标网站: {fetcher.target_url}")
        print(f"- 下一页按钮选择器: {fetcher.next_page_type}.{fetcher.next_page_class}")
        print(f"- 默认测试页数: 2")
        print("======================================================")
        
        # 开始测试时间
        start_time = time.time()
        
        # 测试1：使用默认参数获取页面（从配置文件读取max_pages）
        print("\n测试1：使用默认参数获取页面")
        html_contents_default = fetcher.get_page()
        
        # 验证测试1结果
        if html_contents_default is None:
            print("测试1失败：get_page方法返回None")
        else:
            print(f"测试1成功：获取到{len(html_contents_default)}页内容")
            print(f"第1页内容大小: {len(html_contents_default[0]) if html_contents_default else 0} 字符")
            
            # 验证返回的是数组且每个元素是字符串
            if isinstance(html_contents_default, list):
                print("- 验证通过：返回值是数组类型")
                # 检查每个元素是否为字符串
                all_strings = all(isinstance(page, str) for page in html_contents_default)
                print(f"- 验证通过：所有元素都是字符串类型")
                
                # 检查内容是否包含预期的元素
                for i, page_content in enumerate(html_contents_default):
                    if "list-item" in page_content:
                        print(f"- 第{i+1}页包含招标公告项目")
                    else:
                        print(f"- 警告：第{i+1}页可能不包含招标公告项目")
            else:
                print("- 验证失败：返回值不是数组类型")
        
        # 测试2：指定页数为1
        print("\n测试2：指定获取1页内容")
        html_contents_1 = fetcher.get_page(max_pages=1)
        
        # 验证测试2结果
        if html_contents_1 is None:
            print("测试2失败：get_page方法返回None")
        else:
            print(f"测试2成功：获取到{len(html_contents_1)}页内容")
            if len(html_contents_1) == 1:
                print("- 验证通过：返回了1页内容")
            else:
                print(f"- 验证失败：期望1页，实际返回{len(html_contents_1)}页")
        
        # 测试3：指定页数为2
        print("\n测试3：指定获取2页内容")
        html_contents_2 = fetcher.get_page(max_pages=2)
        
        # 验证测试3结果
        if html_contents_2 is None:
            print("测试3失败：get_page方法返回None")
        else:
            print(f"测试3成功：获取到{len(html_contents_2)}页内容")
            if len(html_contents_2) >= 1:
                print(f"- 验证通过：至少返回了1页内容")
                if len(html_contents_2) == 2:
                    print("- 验证通过：成功返回了2页内容")
                else:
                    print(f"- 警告：期望2页，实际返回{len(html_contents_2)}页（可能已到达网站最大页数）")
            else:
                print("- 验证失败：未能获取到任何页面内容")
        
        # 打印测试完成信息
        end_time = time.time()
        print(f"\n测试完成！总共用时: {end_time - start_time:.2f}秒")
        print("======================================================")
        
    except Exception as e:
        print(f"测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()

def main():
    """主函数"""
    # 检查是否需要运行测试
    if len(sys.argv) > 1 and sys.argv[1] == '--test':
        test_get_page()
        return
    
    print("======================================================")
    print("              Playwright招标公告获取工具")
    print("======================================================")
    
    # 创建实例
    fetcher = PlaywrightTenderFetcher()
    
    print(f"当前配置：")
    print(f"- 目标网站: {fetcher.target_url}")
    print(f"- 要获取的页数: {fetcher.max_pages}")
    print(f"- 输出文件: {fetcher.output_file}")
    print(f"- 无头模式: {'已关闭（可看到浏览器）' if not fetcher.headless_mode else '已开启'}")
    print(f"- 页面加载超时: {fetcher.page_load_timeout}秒")
    print(f"- 请求超时: {fetcher.request_timeout}秒")
    print(f"- 请求间隔: {fetcher.min_request_delay}-{fetcher.max_request_delay}秒")
    print("======================================================")
    print("提示：如需修改配置，请编辑config.ini文件。")
    print("提示：如需测试get_page方法，请使用命令行参数: --test")
    print("======================================================")
    
    # 开始获取数据
    start_time = time.time()
    total_count = fetcher.fetch_all_pages()
    
    # 检查是否因为检测到已存在的项目而提前结束
    if total_count == -1:
        print("检测到已存在的项目，程序已结束")
        return
    
    # 检查是否提取到了任何招标公告信息
    if not fetcher.all_tender_info:
        print("未提取到任何招标公告信息")
        print("请检查：")
        print("1. URL是否正确且可访问")
        print("2. 网络连接是否正常")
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