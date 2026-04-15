from playwright.sync_api import sync_playwright
import time

def scrape_wq_operators_full_v2():
    with sync_playwright() as p:
        # headless=False 必须开启，不然你看不见界面
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        
        print("1. 正在打开 WorldQuant 平台...")
        # 直接去目标页面，如果没登录会自动跳到登录页
        page.goto("https://platform.worldquantbrain.com/learn/operators")
        
        # ==========================================
        # 核心修改点：在这里把控制权完全交给你
        # ==========================================
        print("\n" + "="*50)
        print("请在弹出的浏览器中进行操作：")
        print("1. 完成登录。")
        print("2. 如果登录后跳到了其他页面，请手动点击导航栏回到 Learn -> Operators 页面。")
        print("3. 等待 Operators 列表在浏览器中完全显示出来。")
        input("★ 准备好之后，请在终端里按【回车键】让脚本继续执行...")
        print("="*50 + "\n")
        # ==========================================

        print("2. 收到指令，开始执行自动展开操作...")
        
        # 稍微等两秒，确保你按回车时页面没有在刷新
        time.sleep(2) 

        # 查找所有的 Show More 按钮
        # 这里的定位器需要根据实际情况调整，通常用文本内容定位比较准
        # 使用 get_by_role 或 get_by_text 更符合现代 Playwright 的写法
        show_more_buttons = page.get_by_text("Show more", exact=False)
        
        count = show_more_buttons.count()
        print(f"共发现 {count} 个 Show More 按钮，准备开始点击...")

        if count == 0:
            print("【警告】没有找到任何 Show More 按钮！请检查：")
            print("1. 你是否在正确的页面？")
            print("2. 网页的按钮文字是不是变成了其他词（比如全大写的 SHOW MORE）？")
        else:
            for i in range(count):
                try:
                    # 依次点击每一个按钮
                    show_more_buttons.nth(i).click()
                    # 打印进度，以免你觉得程序又卡死了
                    if (i + 1) % 10 == 0:
                        print(f"已点击 {i + 1} / {count} 个...")
                    time.sleep(0.5) 
                except Exception as e:
                    print(f"点击第 {i+1} 个按钮时出错: {e}")

        print("3. 所有详情已展开，等待 5 秒钟进行最终渲染...")
        time.sleep(5) 

        print("4. 正在保存页面内容...")
        # 现在的 page.content() 就是包含了所有详细解释的完整 HTML
        html_content = page.content()
        # 将整个页面的纯文本也保存一份，方便直接搜索阅读
        text_content = page.inner_text("body")

        with open("wq_operators_full.html", "w", encoding="utf-8") as f:
            f.write(html_content)
            
        with open("wq_operators_full.txt", "w", encoding="utf-8") as f:
            f.write(text_content)
            
        print("✅ 抓取成功！文件已保存。")
        browser.close()

if __name__ == "__main__":
    scrape_wq_operators_full_v2()