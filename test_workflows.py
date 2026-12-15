# -*- coding: utf-8 -*-
"""端到端测试 n8n 工作流：POST 工单到 webhook，验证返回。"""
import requests, json, sys

TICKET = "客户王伟反馈，刚买的 X200 设备开机黑屏，明天上午就要用来投标，非常着急，还在保修期内。"

def test_webhook(path, label):
    url = f"http://localhost:5678/webhook/{path}"
    print(f"\n=== {label} ===")
    print(f"POST {url}")
    try:
        resp = requests.post(url, json={"ticket": TICKET}, timeout=60)
        print(f"HTTP {resp.status_code}")
        try:
            print(json.dumps(resp.json(), ensure_ascii=False, indent=2)[:1500])
        except Exception:
            print(resp.text[:800])
    except Exception as e:
        print(f"请求失败: {e}")
        return False
    return resp.status_code == 200

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    ok = True
    if which in ("9", "all"):
        ok &= test_webhook("ticket-basic", "Step 9 基础工作流")
    if which in ("10", "all"):
        ok &= test_webhook("ticket-intake-v2", "Step 10 完整工作流（作品①）")
    sys.exit(0 if ok else 1)
