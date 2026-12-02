import UnityPy
import os
import re

game_data_path = rf"game_data_path"
output_file = "深度提取结果.txt"

# 匹配合法的日文（平假名、片假名、汉字）
# jp_pattern：“日文探测器”。
# \u3040-\u309F 是平假名 , \u30A0-\u30FF 是片假名
# \u4E00-\u9FAF 是汉字。只要字符串里有这些，就说明大概率是台词。
jp_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')

extracted_texts = set()


# 重点解释 0xD800 <= ord(c) <= 0xDFFF：计算机里有个叫 Unicode 的编码系统。D800 到 DFFF 这段区间叫“代理区”（Surrogates）。
# 可能会爆出的 \udce4 编码错误就是在这。当一段二进制乱码被强行当成文本读取时，就会生成这种非法字符。
# 这个条件就是：只要发现这种烂字符，直接把它揪出来扔掉，不让它污染文件！
def is_valid_text(text):
    """判断是否是合法的有效文本（单行安检）"""
    if not isinstance(text, str):
        return False
    # 剔除乱码和代理字符
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        return False
    # 必须包含日文
    if not jp_pattern.search(text):
        return False
    # 过滤掉太短的（比如单个标点）
    if len(text.strip()) < 2:
        return False
    
    # 【新增】如果这行日文短得可怜，且全是网址/英文字母，也过滤掉（防止误伤）
    # 比如 "www.abc.com/日本" 这种就不要了
    if len(text) > 20 and sum(1 for c in text if '\u4e00' <= c <= '\u9fff' or '\u3040' <= c <= '\u30ff') < 3:
        return False
        
    return True

def process_text_string(text_block):
    """把一个多行文本块按行拆开，逐行安检"""
    if not isinstance(text_block, str):
        return
    # 按换行符拆分
    lines = text_block.splitlines()
    for line in lines:
        line = line.strip()
        if is_valid_text(line):
            extracted_texts.add(line)

print("开始逐行扫描，精准过滤中...")
for root, dirs, files in os.walk(game_data_path):
    for file in files:
        if not (file.endswith('.assets') or file.endswith('.bundle')):
            continue
            
        file_path = os.path.join(root, file)
        try:
            env = UnityPy.load(file_path)
        except Exception:
            continue

        for obj in env.objects:
            # 1. 处理 TextAsset
            if obj.type.name == "TextAsset":
                try:
                    data = obj.read()
                    if hasattr(data, 'm_Script') and isinstance(data.m_Script, str):
                        # 丢进逐行处理器
                        process_text_string(data.m_Script)
                except Exception:
                    pass
            
            # 2. 处理 MonoBehaviour
            elif obj.type.name == "MonoBehaviour":
                try:
                    data = obj.read()
                    for attr, value in data.__dict__.items():
                        if isinstance(value, str):
                            # 如果是字符串，丢进逐行处理器
                            process_text_string(value)
                        elif isinstance(value, list):
                            # 如果是列表，遍历里面的每一项
                            for item in value:
                                if isinstance(item, str):
                                    process_text_string(item)
                except Exception:
                    pass

# 写入文件（这次不用加长长的分隔符了，每行一句直接排排坐）
with open(output_file, 'w', encoding='utf-8', errors='ignore') as f:
    for text in sorted(list(extracted_texts)):
        f.write(text + '\n')

print(f"提取完成！精准榨取了 {len(extracted_texts)} 行纯正文本。")