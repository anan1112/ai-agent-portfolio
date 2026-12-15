import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")

url = "https://api.deepseek.com/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}
payload = {
    "model": "deepseek-v4-flash",
    "messages": [
        {"role": "user", "content": "你好，请回复一句测试成功"},
    ],
    "stream": False,
}

try:
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    print("模型回复：", data["choices"][0]["message"]["content"])
except Exception as exc:
    print("请求失败：", exc)
