from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import time
import os
import platform
import random

class AdvancedBrowserAutomation:
    def __init__(self, headless=False):
        self.headless = headless
        self.driver = None
        self.edge_options = self._configure_browser_options()
        self.timeout = 30  # 默认超时时间(秒)
        
    def _configure_browser_options(self):
        """配置Edge浏览器选项，优化自动化体验"""
        options = Options()
        
        # 基础配置
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--disable-extensions")
        options.add_argument("--remote-allow-origins=*")
        
        # 无头模式配置
        if self.headless:
            options.add_argument("--headless=new")  # 使用新版无头模式
            options.add_argument("--disable-features=VizDisplayCompositor")
        
        # 自动化控制配置
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        # 性能优化
        options.add_argument("--disable-images")  # 禁用图片加载以提高速度
        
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
                    print(f"在 {path} 找到Edge浏览器")
                    self.edge_options.binary_location = path
                    return True
        
        print("未找到Edge浏览器安装。Windows系统通常预装了Edge浏览器。")
        return False
    
    def start_browser(self):
        """启动Edge浏览器"""
        print("正在启动Edge浏览器...")
        try:
            self.driver = webdriver.Edge(options=self.edge_options)
            print("Edge浏览器启动成功")
            self.driver.set_page_load_timeout(self.timeout)
            return True
        except Exception as e:
            print(f"启动Edge浏览器时出错: {str(e)}")
            return False
    
    def robust_send_keys(self, element, value):
        """更健壮的输入方法，确保值被正确输入"""
        # 先点击元素使其获得焦点
        print(f"点击元素以获得焦点...")
        element.click()
        time.sleep(0.5 + random.random())  # 添加随机延迟
        
        # 清除现有的值
        element.clear()
        time.sleep(0.5 + random.random())  # 添加随机延迟
        
        # 尝试使用常规的send_keys方法
        element.send_keys(value)
        time.sleep(1 + random.random())  # 添加随机延迟
        
        # 验证输入是否成功
        input_value = element.get_attribute('value')
        if input_value != value:
            print(f"输入验证失败: 预期'{value}', 实际'{input_value}'")
            # 尝试使用JavaScript设置值作为备选方案
            self.driver.execute_script("arguments[0].value = arguments[1];", element, value)
            time.sleep(1 + random.random())  # 添加随机延迟
            # 触发输入事件以确保页面识别输入
            self.driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", element)
            time.sleep(1 + random.random())  # 添加随机延迟
            # 再次验证
            input_value = element.get_attribute('value')
            print(f"使用JavaScript设置后的值: '{input_value}'")
        return input_value
    
    def setup_browser_evasion(self):
        """设置浏览器反检测机制"""
        # 使用JavaScript覆盖alert方法，防止警告框打断流程
        print("设置浏览器反检测机制...")
        self.driver.execute_script("""
            // 覆盖window.alert方法
            window.originalAlert = window.alert;
            window.alert = function(message) {
                console.log('捕获到警告框: ' + message);
            };
            
            // 同样覆盖confirm方法
            window.originalConfirm = window.confirm;
            window.confirm = function(message) {
                console.log('捕获到确认框: ' + message);
                return true;
            };
            
            // 覆盖prompt方法
            window.originalPrompt = window.prompt;
            window.prompt = function(message) {
                console.log('捕获到输入框: ' + message);
                return '';
            };
        """)
    
    def search_project(self, project_name, target_url="https://ggzyjy.xgw.ningde.gov.cn/gcjs/engineeringConstruction2.html"):
        """搜索特定项目并点击查看详情"""
        if not self.driver:
            print("浏览器未启动，无法执行操作")
            return False
        
        try:
            # 访问目标网站
            print(f"正在访问: {target_url}")
            self.driver.get(target_url)
            time.sleep(3 + random.random())  # 等待页面加载
            
            # 设置反检测机制
            self.setup_browser_evasion()
            
            # 在搜索前先点击"工程施工"分类
            try:
                print("查找并点击'工程施工'分类...")
                engineering_construction = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//li[contains(@class, 'label-list') and @data-value='工程施工']"))
                )
                engineering_construction.click()
                print("已点击'工程施工'分类")
                time.sleep(2 + random.random())  # 等待分类切换完成
            except Exception as e:
                print(f"点击'工程施工'分类时出错: {str(e)}")
                # 尝试使用其他方式定位
                try:
                    engineering_construction = self.driver.find_element(By.XPATH, "//li[text()='工程施工']")
                    engineering_construction.click()
                    print("已通过文本找到并点击'工程施工'分类")
                    time.sleep(2 + random.random())
                except Exception as e2:
                    print(f"再次尝试点击'工程施工'分类时出错: {str(e2)}")
                    # 继续执行，不中断流程
            
            # 初始化变量
            search_performed = False
            
            try:
                # 查找搜索框
                print("查找搜索框...")
                search_input = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "key-search"))
                )
                print("搜索框找到成功")
                
                # 第二步：直接构造GET请求URL绕过前端验证
                print("尝试直接构造GET请求URL绕过前端验证...")
                # 编码搜索关键词
                encoded_project_name = self.driver.execute_script("return encodeURIComponent(arguments[0]);", project_name)
                print(f"编码后的项目名称: {encoded_project_name}")
                
                # 构造搜索URL
                search_url = f"{target_url}?key={encoded_project_name}"
                print(f"尝试直接访问搜索URL: {search_url}")
                self.driver.get(search_url)
                time.sleep(5 + random.random())
                search_performed = True
                
                # 第三步：如果URL访问后没有结果，使用健壮方法输入关键词
                if "未找到" in self.driver.page_source:
                    print("URL直接访问没有结果，尝试健壮输入方法...")
                    
                    # 使用健壮的方法输入关键词
                    print("使用健壮方法输入关键词...")
                    input_value = self.robust_send_keys(search_input, project_name)
                    time.sleep(2 + random.random())  # 增加等待时间以确保关键词正确输入
                    
                    # 验证输入
                    input_value = search_input.get_attribute('value')
                    print(f"搜索框值: '{input_value}'")
                    
                    # 查找搜索按钮
                    print("查找搜索按钮...")
                    search_button = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'search-btn')]"))
                    )
                    print(f"搜索按钮属性: class='{search_button.get_attribute('class')}'")
                    
                    # 点击搜索按钮
                    print("点击搜索按钮...")
                    search_button.click()
                    time.sleep(3 + random.random())
                
            except Exception as e:
                print(f"搜索过程中出错: {str(e)}")
                
                # 如果出错，尝试使用备选方案
                try:
                    # 确保搜索框存在
                    if 'search_input' not in locals():
                        search_input = WebDriverWait(self.driver, 10).until(
                            EC.presence_of_element_located((By.ID, "key-search"))
                        )
                    
                    # 直接使用send_keys和submit
                    print("尝试使用备用搜索方法...")
                    search_input.clear()
                    time.sleep(1 + random.random())
                    search_input.send_keys(project_name)
                    time.sleep(2 + random.random())
                    search_input.submit()
                    print("已提交搜索")
                    search_performed = True
                except Exception as e2:
                    print(f"备用搜索方法也失败: {str(e2)}")
            
            # 等待搜索结果加载
            print("搜索结果加载中，等待10秒让页面完全加载...")
            time.sleep(10 + random.random())
            
            # 添加调试信息：打印当前URL和页面标题
            print(f"当前页面URL: {self.driver.current_url}")
            print(f"当前页面标题: {self.driver.title}")
            
            # 查找并点击匹配的结果
            return self._find_and_click_result(project_name)
            
        except Exception as e:
            print(f"执行操作时出错: {str(e)}")
            return False
    
    def _find_and_click_result(self, search_keyword):
        """查找并点击匹配的搜索结果"""
        print("查找匹配的招标信息...")
        try:
            # 优化等待条件，尝试多种可能的结果容器选择器
            print("等待搜索结果容器加载...")
            self._wait_for_result_container()
            
            # 查找所有结果项
            results = self.driver.find_elements(By.CSS_SELECTOR, "div.list-item, table tr")
            found = False
            
            for index, result in enumerate(results):
                try:
                    # 尝试获取标题元素
                    title_element = None
                    try:
                        title_element = result.find_element(By.CSS_SELECTOR, "a")
                    except:
                        try:
                            title_element = result.find_element(By.CSS_SELECTOR, "td:first-child")
                        except:
                            continue
                    
                    title_text = title_element.text.strip()
                    
                    # 如果标题太短，跳过
                    if len(title_text) < 10:
                        continue
                    
                    print(f"检查结果 {index+1}: {title_text[:50]}...")
                    
                    # 检查标题是否包含搜索关键词
                    if search_keyword in title_text:
                        print(f"找到匹配的结果: {title_text}")
                        
                        # 获取当前窗口句柄
                        original_window = self.driver.current_window_handle
                        
                        try:
                            # 点击链接，在新窗口打开
                            title_element.click()
                        except:
                            # 如果直接点击失败，尝试使用JavaScript点击
                            self.driver.execute_script("arguments[0].click();", title_element)
                        
                        # 等待新窗口打开
                        WebDriverWait(self.driver, 10).until(
                            EC.number_of_windows_to_be(2)
                        )
                        
                        # 切换到新窗口
                        for window_handle in self.driver.window_handles:
                            if window_handle != original_window:
                                self.driver.switch_to.window(window_handle)
                                break
                        
                        print("已切换到新窗口")
                        
                        # 在新窗口中查找并点击特定的div元素
                        found = self._perform_actions_in_new_window()
                        break
                except Exception as e:
                    print(f"处理结果项时出错: {str(e)}")
                    continue
            
            if not found:
                print("未找到匹配的招标信息")
                # 打印当前页面的URL和部分内容用于调试
                print(f"当前URL: {self.driver.current_url}")
                print(f"页面内容预览: {self.driver.page_source[:500]}")
                return False
            
            return True
            
        except Exception as e:
            print(f"查找搜索结果时出错: {str(e)}")
            return False
    
    def _wait_for_result_container(self):
        """等待结果容器加载完成"""
        try:
            # 尝试第一种选择器
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.list"))
            )
            print("成功找到 div.list 元素")
        except:
            try:
                # 尝试第二种选择器
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "table.grid"))
                )
                print("成功找到 table.grid 元素")
            except:
                try:
                    # 尝试第三种选择器
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "div.results"))
                    )
                    print("成功找到 div.results 元素")
                except:
                    print("警告: 无法找到标准的结果容器，但继续尝试查找结果")
    
    def _perform_actions_in_new_window(self):
        """在新窗口中执行操作"""
        try:
            # 等待页面加载完成
            time.sleep(3 + random.random())
            
            # 查找可能的操作按钮或链接
            print("在新窗口中查找相关操作按钮...")
            action_elements = self.driver.find_elements(By.XPATH, 
                "//a[contains(text(), '招标文件') or contains(text(), '下载') or contains(@class, 'btn')]")
            
            for action_element in action_elements[:5]:  # 只尝试前5个按钮
                try:
                    print(f"尝试点击: {action_element.text}")
                    action_element.click()
                    print("已点击操作按钮")
                    return True
                except:
                    continue
            
            # 如果没有找到特定按钮，至少确认我们成功打开了新窗口
            print("已成功打开招标详情页面")
            return True
        except Exception as e:
            print(f"在新窗口中执行操作时出错: {str(e)}")
            return True  # 即使无法点击特定元素，至少我们成功打开了页面
    
    def close_browser(self):
        """关闭浏览器"""
        if self.driver:
            print("正在关闭浏览器...")
            self.driver.quit()
            print("浏览器已关闭")


def main():
    """主函数"""
    print("======================================================")
    print("              高级浏览器自动化工具")
    print("                 招标信息搜索系统")
    print("======================================================")
    
    # 创建自动化工具实例
    # 设置为True可以无头运行，False显示浏览器界面
    automation_tool = AdvancedBrowserAutomation(headless=False)
    
    # 检查Edge浏览器是否可用
    if not automation_tool.check_edge_installation():
        print("无法找到Edge浏览器，程序退出")
        return
    
    # 启动浏览器
    if not automation_tool.start_browser():
        print("无法启动浏览器，程序退出")
        return
    
    try:
        # 设置要搜索的项目名称
        project_name = "霞浦县城乡供水一体化工程七都溪渡头堰坝防渗加固项目"
        print(f"\n准备搜索项目: '{project_name}'")
        
        # 执行搜索和点击操作
        success = automation_tool.search_project(project_name)
        
        if success:
            print("\n✅ 操作执行成功")
            # 等待用户查看结果
            print("按Enter键继续...")
            input()
        else:
            print("\n❌ 操作执行失败")
            
    except KeyboardInterrupt:
        print("\n程序被用户中断")
    except Exception as e:
        print(f"\n程序运行时发生错误: {str(e)}")
    finally:
        # 关闭浏览器
        automation_tool.close_browser()


if __name__ == "__main__":
    main()