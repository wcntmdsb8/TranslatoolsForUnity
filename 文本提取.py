"""
⚠️注意: 这个文件是高度定制化的，专门针对某个游戏的文本提取而写的。
因此, 需要根据提取到的文本格式进行修改, 以适应不同游戏的文本提取需求。
此文件只是一个示例, 仅供参考, 不保证适用于所有游戏。(如果自己懒得写直接把文本丢给AI就行😊)
"""


import re
import json

input_file = "深度提取结果.txt"
output_file = "待翻译模板.txt"
extracted_texts = set()

jp_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')

def add_text(text):
    text = text.strip()
    if text and jp_pattern.search(text) and len(text) > 1:
        extracted_texts.add(text)

with open(input_file, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. 提取 JSON 部分（过滤掉 Live2D 的 cdi3 文件）
text_asset_pattern = re.compile(r'\[TextAsset:\s*(.*?)\]\s*(\{.*?\})\s*-{10,}', re.DOTALL)
json_matches = text_asset_pattern.findall(content)

for name, json_str in json_matches:
    # 【极其关键】绝对不碰 Live2D 配置文件
    if name.endswith('.cdi3'):
        continue
    try:
        data = json.loads(json_str)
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
    except:
        pass

# 2. 提取 TSV 剧本部分（处理 main1 这种）
# 先将 JSON 部分从原文本里移除，防止干扰
content_without_json = text_asset_pattern.sub('', content)

# 按行处理
for line in content_without_json.split('\n'):
    # 这个正则匹配我们的 TSV 剧本行：以 scenario_id 开头，用 \t 分隔
    # 比如：prolog    text        (空)  兄さん、朝ですよ！
    parts = line.split('\t')
    if len(parts) >= 4:
        type_col = parts[1].strip()
        value_col = parts[3].strip()
        
        # 只要 type 是 text 或 name，我们就提取 value
        if type_col in ['text', 'name']:
            add_text(value_col)

# 3. 过滤掉一些明显的废话（比如单独一个“――”或省略号）
clean_texts = set()
for t in extracted_texts:
    # 如果去掉标点后为空，说明全是符号，跳过
    if not re.sub(r'[\s\W_]+', '', t):
        continue
    clean_texts.add(t)

with open(output_file, 'w', encoding='utf-8') as f:
    for text in sorted(list(clean_texts)):
        if "=" not in text:
            f.write(f"{text}={text}\n")

print(f"去粗取精完毕！提取到 {len(clean_texts)} 条纯剧情文本，已保存至 {output_file}")