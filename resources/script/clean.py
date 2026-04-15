import json
import re

def clean_wq_operators_txt(input_file, output_file):
    # 读取你用 Playwright 抓取的纯文本
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. 去除头部和尾部的无用导航信息
    # 找到第一个真正的算子起点（例如 "abs(x)"），通常在 "Arithmetic" 或 "Unlock more complex operators..." 之后
    # 这里我们使用一个简单的特征词进行截断，你可以根据实际文件开头微调
    start_keyword = "Unlock more complex operators"
    if start_keyword in content:
        content = content.split(start_keyword, 1)[1]

    # 2. 以 "Show less" (或 "Show more") 为锚点进行切分和正则提取
    # 在你抓取的文本中，结构通常是：
    # 算子语法
    # 级别 (如 base)
    # 简短描述
    # Show less
    # 详细描述 (可能包含多行，直到下一个算子)
    
    # 匹配每个算子块的正则表达式
    # 逻辑：非贪婪匹配直到遇到 "Show less"，然后再匹配后面的详情，直到下一个算子特征出现
    pattern = re.compile(
        r'(?P<syntax>[^\n]+)\n'       # 第一行：算子语法，例如 abs(x)
        r'(?P<level>[A-Za-z]+)\n'     # 第二行：级别，例如 base
        r'(?P<summary>[^\n]+)\n'      # 第三行：简述
        r'Show less\n'                # 锚点
        r'(?P<details>.*?)(?=\n[^\n]+\n[A-Za-z]+\n[^\n]+\nShow less|\Z)', # 详情，直到下一个算子的语法/级别/简述/Show less出现，或文件结尾
        re.DOTALL
    )

    operators_data = []
    
    for match in pattern.finditer(content):
        # 提取并去除多余的首尾空格/换行
        syntax = match.group('syntax').strip()
        level = match.group('level').strip()
        summary = match.group('summary').strip()
        details = match.group('details').strip()
        
        # 过滤掉可能的脏数据（如果匹配到了导航栏之类的）
        if len(syntax) > 100 or "User menu" in syntax:
            continue

        operators_data.append({
            "operator_syntax": syntax,
            "level": level,
            "summary": summary,
            "detailed_explanation": details
        })

    print(f"清洗完成！共成功提取 {len(operators_data)} 个算子。")

    # 3. 保存为 Agent 最喜欢的 JSON 格式
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(operators_data, f, ensure_ascii=False, indent=4)
        
    print(f"结构化数据已保存至: {output_file}")

if __name__ == "__main__":
    # 输入你刚刚抓取到的 txt 文件名，输出为清洗后的 json
    clean_wq_operators_txt("wq_operators_full.txt", "wq_operators_cleaned.json")