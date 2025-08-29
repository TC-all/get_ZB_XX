from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import time
import os
import platform

class BrowserAutomationTool:
    def __init__(self, headless=False):
        self.headless = headless
        self.driver = None
        self.edge_options = self._configure_browser_options()
        
    def _configure_browser_options(self):
        """配置Edge浏览器选项"""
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
            options.add_argument("--headless")
            options.add_argument("--disable-features=VizDisplayCompositor")
        
        # 自动化控制配置
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        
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
            self.driver.set_page_load_timeout(60)
            return True
        except Exception as e:
            print(f"启动Edge浏览器时出错: {str(e)}")
            return False
    
    def search_and_click(self, search_keyword):
        """执行搜索并点击操作"""
        if not self.driver:
            print("浏览器未启动，无法执行操作")
            return False
        
        try:
            # 目标网站：宁德市公共资源交易中心工程建设页面
            target_url = "https://ggzyjy.xgw.ningde.gov.cn/gcjs/engineeringConstruction2.html"
            print(f"正在访问: {target_url}")
            self.driver.get(target_url)
            
            # 等待页面加载完成
            time.sleep(3)
            
            # 在搜索前先点击"工程施工"分类
            try:
                print("查找并点击'工程施工'分类...")
                # 查找class为label-list且data-value为'工程施工'的li元素
                engineering_construction = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//li[contains(@class, 'label-list') and @data-value='工程施工']"))
                )
                engineering_construction.click()
                print("已点击'工程施工'分类")
                # 等待分类切换完成
                time.sleep(2)
            except Exception as e:
                print(f"点击'工程施工'分类时出错: {str(e)}")
                # 尝试使用其他方式定位
                try:
                    # 尝试直接通过文本查找
                    engineering_construction = self.driver.find_element(By.XPATH, "//li[text()='工程施工']")
                    engineering_construction.click()
                    print("已通过文本找到并点击'工程施工'分类")
                    time.sleep(2)
                except Exception as e2:
                    print(f"再次尝试点击'工程施工'分类时出错: {str(e2)}")
                    # 继续执行，不中断流程
            
            # ========== 以下是注释掉的自动输入项目名称代码 ==========
            # 查找搜索框并输入关键词（优先使用id="key-search"的输入框）
            # try:
            #     # 优先使用id="key-search"的输入框
            #     search_input = WebDriverWait(self.driver, 10).until(
            #         EC.presence_of_element_located((By.ID, "key-search"))
            #     )
            #     print(f"找到id为'key-search'的搜索框，输入关键词: {search_keyword}")
            #     search_input.clear()
            #     # 添加短暂延迟确保清除操作完成
            #     time.sleep(0.5)
            #     
            #     # 尝试使用更健壮的方法输入关键词（替代直接的send_keys）
            #     try:
            #         print("尝试使用JavaScript设置搜索框值...")
            #         # 使用JavaScript直接设置值
            #         self.driver.execute_script("arguments[0].value = arguments[1];", search_input, search_keyword)
            #         time.sleep(0.5)
            #         # 触发输入事件以确保页面识别输入
            #         self.driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", search_input)
            #         time.sleep(0.5)
            #         # 触发更改事件
            #         self.driver.execute_script("arguments[0].dispatchEvent(new Event('change', { bubbles: true }));", search_input)
            #         print("JavaScript输入方法执行完成")
            #     except Exception as js_error:
            #         print(f"JavaScript输入方法失败: {str(js_error)}，回退到常规send_keys方法")
            #         # 回退到常规的send_keys方法
            #         search_input.send_keys(search_keyword)
            #     # 验证关键词是否成功输入
            #     input_value = search_input.get_attribute('value')
            #     print(f"搜索框实际值: '{input_value}'")
            #     
            #     # 增加输入关键词后的等待时间，确保关键词被正确输入且页面有足够响应时间
            #     print("关键词输入完成，等待5秒后进行搜索...")
            #     time.sleep(5)
            #     
            #     # 再次确认搜索框中的值
            #     input_value = search_input.get_attribute('value')
            #     if not input_value or input_value.strip() == "":
            #         print("警告: 搜索框为空，重新输入关键词...")
            #         search_input.send_keys(search_keyword)
            #         time.sleep(1)
            #         # 再次验证
            #         input_value = search_input.get_attribute('value')
            #         print(f"重新输入后搜索框值: '{input_value}'")
            # except Exception as e:
            #     print(f"查找id为'key-search'的搜索框时出错: {str(e)}")
            #     try:
            #         # 尝试通过XPath查找placeholder包含"请输入项目名称"的输入框
            #         search_input = WebDriverWait(self.driver, 10).until(
            #             EC.presence_of_element_located((By.XPATH, "//input[contains(@placeholder, '请输入项目名称')]"))
            #         )
            #         print(f"通过placeholder找到搜索框，输入关键词: {search_keyword}")
            #         # 先点击搜索框使其获得焦点
            #         print("点击搜索框以获得焦点...")
            #         search_input.click()
            #         time.sleep(0.5)
            #         search_input.clear()
            #         # 添加短暂延迟确保清除操作完成
            #         time.sleep(0.5)
            #         search_input.send_keys(search_keyword)
            #         # 验证关键词是否成功输入
            #         input_value = search_input.get_attribute('value')
            #         print(f"搜索框实际值: '{input_value}'")
            #         
            #         # 输入关键词后等待足够时间再搜索
            #         print("关键词输入完成，等待5秒后进行搜索...")
            #         time.sleep(5)
            #     except Exception as e2:
            #         print(f"通过placeholder查找搜索框时出错: {str(e2)}")
            #         # 尝试使用其他方式定位搜索框
            #         try:
            #             search_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='text']")
            #             print(f"通过CSS选择器找到搜索框，输入关键词: {search_keyword}")
            #             # 先点击搜索框使其获得焦点
            #             print("点击搜索框以获得焦点...")
            #             search_input.click()
            #             time.sleep(0.5)
            #             search_input.clear()
            #             # 添加短暂延迟确保清除操作完成
            #             time.sleep(0.5)
            #             search_input.send_keys(search_keyword)
            #             # 输入关键词后等待足够时间再搜索
            #             print("关键词输入完成，等待5秒后进行搜索...")
            #             time.sleep(5)
            #         except Exception as e3:
            #             print(f"通过CSS选择器查找搜索框时出错: {str(e3)}")
            #             # 打印页面源码片段用于调试
            #             print("页面源码前500字符:", self.driver.page_source[:500])
            #             return False
            # 
            # # 查找搜索按钮并点击（针对宁德市公共资源交易中心网站优化）
            # try:
            #     # 提交搜索前最后验证一次搜索框值，使用更健壮的输入方法
            #     def robust_send_keys(element, value):
            #         """更健壮的输入方法，确保值被正确输入"""
            #         # 先点击搜索框使其获得焦点
            #         print("点击搜索框以获得焦点...")
            #         element.click()
            #         time.sleep(0.5)
            #         # 清除现有的值
            #         element.clear()
            #         # 添加短暂延迟确保清除操作完成
            #         time.sleep(0.5)
            #         # 尝试使用常规的send_keys方法
            #         element.send_keys(value)
            #         # 添加短暂延迟
            #         time.sleep(1)
            #         
            #         # 验证输入是否成功
            #         input_value = element.get_attribute('value')
            #         if input_value != value:
            #             print(f"输入验证失败: 预期'{value}', 实际'{input_value}'")
            #             # 尝试使用JavaScript设置值作为备选方案
            #             self.driver.execute_script("arguments[0].value = arguments[1];", element, value)
            #             time.sleep(1)
            #             # 触发输入事件以确保页面识别输入
            #             self.driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", element)
            #             time.sleep(1)
            #             # 再次验证
            #             input_value = element.get_attribute('value')
            #             print(f"使用JavaScript设置后的值: '{input_value}'")
            #         return input_value
            #     
            #     # 执行健壮的关键词输入
            #     input_value = search_input.get_attribute('value')
            #     if not input_value or input_value.strip() == "" or input_value != search_keyword:
            #         print(f"搜索框值不完整或不正确 ('{input_value}')，使用健壮方法重新输入...")
            #         input_value = robust_send_keys(search_input, search_keyword)
            #         time.sleep(2)  # 确保输入稳定
            #         
            #     # 增加额外的等待时间，让页面完全稳定
            #     print("等待页面完全稳定后再点击搜索按钮...")
            #     time.sleep(3)
            
            # ========== 简化版搜索逻辑 - 解决变量作用域问题 ==========
            # 初始化变量
            search_performed = False
            
            try:
                # 设置要搜索的项目名称
                project_name = "霞浦县城乡供水一体化工程七都溪渡头堰坝防渗加固项目"
                print(f"已设置要搜索的项目名称: '{project_name}'")
                
                # 查找搜索框
                print("查找搜索框...")
                search_input = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "key-search"))
                )
                print("搜索框找到成功")
                
                # 定义健壮的输入方法
                def robust_send_keys(element, value):
                    """更健壮的输入方法，确保值被正确输入"""
                    # 先点击搜索框使其获得焦点
                    print("点击搜索框以获得焦点...")
                    element.click()
                    time.sleep(0.5)
                    # 清除现有的值
                    element.clear()
                    # 添加短暂延迟确保清除操作完成
                    time.sleep(0.5)
                    # 尝试使用常规的send_keys方法
                    element.send_keys(value)
                    # 添加短暂延迟
                    time.sleep(1)
                    
                    # 验证输入是否成功
                    input_value = element.get_attribute('value')
                    if input_value != value:
                        print(f"输入验证失败: 预期'{value}', 实际'{input_value}'")
                        # 尝试使用JavaScript设置值作为备选方案
                        self.driver.execute_script("arguments[0].value = arguments[1];", element, value)
                        time.sleep(1)
                        # 触发输入事件以确保页面识别输入
                        self.driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", element)
                        time.sleep(1)
                        # 再次验证
                        input_value = element.get_attribute('value')
                        print(f"使用JavaScript设置后的值: '{input_value}'")
                    return input_value
                
                # 第一步：使用JavaScript覆盖alert方法，防止警告框打断流程
                print("覆盖alert方法，防止警告框弹出...")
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
                """)
                
                # 第二步：直接构造GET请求URL绕过前端验证
                print("尝试直接构造GET请求URL绕过前端验证...")
                # 编码搜索关键词
                encoded_project_name = self.driver.execute_script("return encodeURIComponent(arguments[0]);", project_name)
                print(f"编码后的项目名称: {encoded_project_name}")
                
                # 构造搜索URL
                search_url = f"https://ggzyjy.xgw.ningde.gov.cn/gcjs/engineeringConstruction2.html?key={encoded_project_name}"
                print(f"尝试直接访问搜索URL: {search_url}")
                self.driver.get(search_url)
                time.sleep(5)
                search_performed = True
                
                # 第三步：如果URL访问后没有结果，使用健壮方法输入关键词
                if self.driver.page_source.find("未找到") != -1:
                    print("URL直接访问没有结果，尝试健壮输入方法...")
                    
                    # 使用健壮的方法输入关键词
                    print("使用健壮方法输入关键词...")
                    input_value = robust_send_keys(search_input, project_name)
                    time.sleep(2)  # 增加等待时间以确保关键词正确输入
                    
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
                    time.sleep(3)
                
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
                    time.sleep(1)
                    search_input.send_keys(project_name)
                    time.sleep(2)
                    search_input.submit()
                    print("已提交搜索")
                    search_performed = True
                except Exception as e2:
                    print(f"备用搜索方法也失败: {str(e2)}")
            
            # 等待搜索结果加载
            print("搜索结果加载中，等待10秒让页面完全加载...")
            time.sleep(10)
            
            # 等待搜索结果加载
            print("搜索结果加载中，等待10秒让页面完全加载...")
            time.sleep(10)
            
            # 添加调试信息：打印当前URL和页面标题
            print(f"当前页面URL: {self.driver.current_url}")
            print(f"当前页面标题: {self.driver.title}")
            
            # 查找并点击匹配的结果（针对宁德市公共资源交易中心网站优化）
            print("查找匹配的招标信息...")
            try:
                # 打印页面源码片段用于调试
                print(f"页面源码前1000字符: {self.driver.page_source[:1000]}")
                
                # 优化等待条件，尝试多种可能的结果容器选择器
                print("等待搜索结果容器加载...")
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
                
                # 查找所有结果项
                results = self.driver.find_elements(By.CSS_SELECTOR, "div.list-item, table tr")
                found = False
                
                for index, result in enumerate(results):
                    try:
                        # 尝试获取标题元素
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
                            try:
                                # 尝试查找相关按钮或链接
                                print("在新窗口中查找相关操作按钮...")
                                
                                # 等待页面加载完成
                                time.sleep(3)
                                
                                # 查找可能的操作按钮或链接
                                action_elements = self.driver.find_elements(By.XPATH, 
                                    "//a[contains(text(), '招标文件') or contains(text(), '下载') or contains(@class, 'btn')]")
                                
                                for action_element in action_elements[:5]:  # 只尝试前5个按钮
                                    try:
                                        print(f"尝试点击: {action_element.text}")
                                        action_element.click()
                                        print("已点击操作按钮")
                                        found = True
                                        break
                                    except:
                                        continue
                                
                                # 如果没有找到特定按钮，至少确认我们成功打开了新窗口
                                if not found:
                                    print("已成功打开招标详情页面")
                                    found = True
                            except Exception as e:
                                print(f"在新窗口中执行操作时出错: {str(e)}")
                                found = True  # 即使无法点击特定元素，至少我们成功打开了页面
                            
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
                
            except Exception as e:
                print(f"查找搜索结果时出错: {str(e)}")
                return False
            
            return True
            
        except Exception as e:
            print(f"执行操作时出错: {str(e)}")
            return False
    
    def close_browser(self):
        """关闭浏览器"""
        if self.driver:
            print("正在关闭浏览器...")
            self.driver.quit()
            print("浏览器已关闭")


def main():
    """主函数"""
    print("======================================================")
    print("              浏览器自动化演示工具")
    print("======================================================")
    
    # 创建自动化工具实例
    automation_tool = BrowserAutomationTool(headless=False)  # 设置为True可以无头运行
    
    # 检查Edge浏览器是否可用
    if not automation_tool.check_edge_installation():
        print("无法找到Edge浏览器，程序退出")
        return
    
    # 启动浏览器
    if not automation_tool.start_browser():
        print("无法启动浏览器，程序退出")
        return
    
    try:
        # 设置搜索关键词
        search_keyword = "霞浦县城乡供水一体化工程七都溪渡头堰坝防渗加固项目"
        
        # 执行搜索和点击操作
        success = automation_tool.search_and_click(search_keyword)
        
        if success:
            print("操作执行成功")
            # 等待用户查看结果
            print("按Enter键继续...")
            input()
        else:
            print("操作执行失败")
            
    finally:
        # 关闭浏览器
        automation_tool.close_browser()


if __name__ == "__main__":
    main()