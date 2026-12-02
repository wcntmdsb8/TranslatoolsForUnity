import requests
import time
import re
import os

url = "http://127.0.0.1:5000/v1/chat/completions"
input_file = "待翻译模板.txt"
output_file = "翻译完成.txt"

def translate_text(jp_text):
    # 【第一步：标签保护】
    # 把 <br> 替换成 [BR]，把 <sprite name="xxx"> 替换成 [SPRITE_xxx]
    safe_jp = jp_text.replace("<br>", "[BR]")
    safe_jp = re.sub(r'<sprite name="([^"]+)">', r'[SPRITE_\1]', safe_jp)
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer sk-123456" 
    }
    data = {
        "model": "sakura",
        "messages": [
            # 【第二步：加强 Prompt】
            {"role": "system", "content": "你是一个轻小说翻译模型。请将日文翻译成简体中文。注意：文本中的 [BR] 代表换行，[SPRITE_xxx] 代表特殊图标，翻译时请务必原样保留这些括号标签，绝不能翻译或删除它们！"},
            {"role": "user", "content": f"将下面的日文文本翻译成中文：{safe_jp}"}
        ],
        "temperature": 0.1,
        "max_tokens": 256,
        "frequency_penalty": 0.2 # 防止复读
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=120)
        response.raise_for_status()
        result_json = response.json()
        
        if "choices" in result_json and len(result_json["choices"]) > 0:
            raw_zh = result_json['choices'][0]['message']['content'].strip()
            raw_zh = raw_zh.replace("翻译：", "").strip()
            
            # 【第三步：标签还原】
            # 如果模型把 [BR] 吃了或者变成了真实换行，我们强行拼回去
            raw_zh = raw_zh.replace("[BR]", "<br>").replace("\n", "<br>")
            raw_zh = re.sub(r'\[SPRITE_([^\]]+)\]', r'<sprite name="\1">', raw_zh)
            
            return raw_zh
        else:
            return None
    except Exception as e:
        print(f"API请求异常: {e}")
        return None

# --- 以下读取和保存逻辑不变 ---
translated_lines = set()
if os.path.exists(output_file):
    with open(output_file, "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line:
                translated_lines.add(line.split("=")[0].strip())

with open(input_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

with open(output_file, "a", encoding="utf-8") as f_out:
    for i, line in enumerate(lines):
        line = line.strip()
        if not line or "=" not in line: 
            continue
            
        jp_text = line.split("=")[0].strip()
        
        if jp_text in translated_lines:
            continue

        if re.match(r'^[a-zA-Z0-9\s\.\,\-\_\(\)/\\!]+$', jp_text) or len(jp_text) < 2:
            f_out.write(f"{jp_text}={jp_text}\n")
            f_out.flush() 
            continue
            
        print(f"[{i+1}/{len(lines)}] 正在翻译: {jp_text[:20]}...") 
        
        zh_text = translate_text(jp_text)
        
        if zh_text is None or zh_text == "":
            zh_text = jp_text
            print(f"  -> ❌ 失败，保留原文")
        else:
            print(f"  -> ✅ 结果: {zh_text[:20]}...")
            
        f_out.write(f"{jp_text}={zh_text}\n")
        f_out.flush() 
        time.sleep(0.1) 

print("\n🎉 提取完成！")