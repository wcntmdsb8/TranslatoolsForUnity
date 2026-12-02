import re
import json

# 你的源文件名和输出文件名
input_file = "深度提取结果.txt"
output_file = "待翻译模板.txt"

extracted_texts = set()

# 用于匹配日文的平假名、片假名和汉字
jp_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')

def add_text(text):
    text = text.strip()
    # 只要包含日文，且不是纯符号，就加进去
    if text and jp_pattern.search(text):
        extracted_texts.add(text)

with open(input_file, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 处理 TextAsset (JSON) 部分
# 因为 JSON 有多行，我们用正则把 [TextAsset: xxx] 到下一个 ---- 之前的内容截取出来
text_asset_pattern = re.compile(r'\[TextAsset:\s*(.*?)\]\s*(\{.*?\})\s*-{10,}', re.DOTALL)
json_matches = text_asset_pattern.findall(content)

for name, json_str in json_matches:
    try:
        # 尝试解析 JSON
        data = json.loads(json_str)
        # 遍历 JSON 找出所有的 "text" 字段
        def find_texts(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k == "text" and isinstance(v, str):
                        add_text(v)
                    else:
                        find_texts(v)
            elif isinstance(obj, list):
                for item in obj:
                    find_texts(item)
        find_texts(data)
    except Exception as e:
        print(f"解析 JSON 失败: {name}，跳过。错误：{e}")

# 2. 处理单行文本部分
# 把刚才匹配到的 JSON 部分从原文本里删掉，剩下的就不会干扰单行匹配了
content_without_json = text_asset_pattern.sub('', content)

# 匹配 [xxx] yyy 格式的单行文本
# 支持 [m_text], [text], [displayName], [hsceneTypes(数组)] 等
line_pattern = re.compile(r'^\[.*?\]\s*(.*)$', re.MULTILINE)
for match in line_pattern.finditer(content_without_json):
    add_text(match.group(1))

# 3. 生成 XUnity 格式 (原文=原文) 并保存
# 按字母/日文发音排序，方便后续查看
sorted_texts = sorted(list(extracted_texts))

with open(output_file, 'w', encoding='utf-8') as f:
    for text in sorted_texts:
        # 防止原文本里本来就有等号，影响 XUnity 识别，这里先跳过极少数带等号的复杂文本
        if "=" not in text:
            f.write(f"{text}={text}\n")

print(f"处理完成！共提取 {len(sorted_texts)} 条不重复的日文文本。")
print(f"请查看文件：{output_file}")