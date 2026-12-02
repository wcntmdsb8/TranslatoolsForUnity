import UnityPy
import os
import re

game_data_path = rf"D:\YTJL\ACT\DECOY群青の魔女\DECOY群青の魔女_Data"
extracted_texts = set()
jp_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')

# 定义一个万能提取函数
def extract_jp_text(obj, attr_name, value):
    if isinstance(value, str):
        if jp_pattern.search(value) and len(value.strip()) > 1:
            extracted_texts.add(f"[{attr_name}] {value.strip()}")
            print(f"发现数组中的日文文本: {item.strip()}")
    elif isinstance(value, (list, tuple, set)):
        # 如果是数组，遍历里面的每一项
        for item in value:
            if isinstance(item, str) and jp_pattern.search(item):
                print(f"发现数组中的日文文本: {item.strip()}")
                extracted_texts.add(f"[{attr_name}(数组)] {item.strip()}")

print("开始深度扫描...")
for root, dirs, files in os.walk(game_data_path):
    for file in files:
        if not file.endswith('.assets') and not file.endswith('.bundle'):
            continue
            
        file_path = os.path.join(root, file)
        try:
            env = UnityPy.load(file_path)
        except Exception:
            continue

        for obj in env.objects:
            if obj.type.name == "MonoBehaviour":
                try:
                    data = obj.read()
                    # 遍历所有字段
                    for attr, value in data.__dict__.items():
                        extract_jp_text(data.m_Name, attr, value)
                except Exception:
                    pass
            
            # 顺便再扫一遍 TextAsset（有的游戏喜欢把一整个 JSON 塞进 TextAsset）
            elif obj.type.name == "TextAsset":
                try:
                    data = obj.read()
                    if data.m_Script and jp_pattern.search(data.m_Script):
                        print(f"发现数组中的日文文本: {data.m_Script.strip()}")
                        extracted_texts.add(f"[TextAsset: {data.m_Name}]\n{data.m_Script}\n")
                except Exception:
                    pass

with open("深度提取结果.txt", 'w', encoding='utf-8') as f:
    for text in extracted_texts:
        f.write(text + '\n' + '-'*40 + '\n')

print(f"跑完了！找到了 {len(extracted_texts)} 条日文文本，去打开 深度提取结果.txt 看看吧。")
