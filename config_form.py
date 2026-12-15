"""配置飞书表单题目：读取现有题目 -> 按字段更新标题/描述/必填。"""
from dotenv import load_dotenv
import os, requests, json

load_dotenv()


def token():
    r = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={
            "app_id": os.getenv("FEISHU_APP_ID"),
            "app_secret": os.getenv("FEISHU_APP_SECRET"),
        },
        timeout=30,
    )
    return r.json()["tenant_access_token"]


t = token()
base = os.getenv("FEISHU_BASE_TOKEN")
tid = os.getenv("FEISHU_TABLE_ID")
fid = os.getenv("FEISHU_FORM_ID")
H = {"Authorization": "Bearer " + t, "Content-Type": "application/json"}
root = f"https://open.feishu.cn/open-apis/base/v3/bases/{base}/tables/{tid}/forms/{fid}/questions"

# 期望的题目配置（按字段名匹配）
DESIRED = {
    "客户": {"title": "客户姓名", "description": "只填姓名本身，不带先生/女士等称呼", "required": True},
    "型号": {"title": "产品型号", "description": "如 9800x3d+5090，未提及可留空", "required": False},
    "故障": {"title": "故障或咨询事项", "description": "简述故障现象或咨询内容", "required": True},
    "紧急程度": {"title": "紧急程度", "description": "high=很急 / medium=一般 / low=不着急", "required": True},
    "在保": {"title": "是否在保", "description": "勾选表示还在保修期内", "required": False},
}

# 1. 读现有题目
resp = requests.get(root, headers=H, timeout=30)
try:
    d = resp.json()
except Exception:
    d = {}
print("读题目 code:", d.get("code"), "| msg:", str(d.get("msg", ""))[:120])
items = (d.get("data") or {}).get("items") or []

if not items:
    print("读不到题目（可能缺 base:form:read 权限），尝试用字段 ID 直接 PATCH 更新")
    # 字段 ID 映射（来自 fields 清单）
    # 复选框（在保）不能作为表单题目，飞书不支持该类型
    field_ids = {
        "客户": "fldYq2EidT",
        "型号": "fldXC6ByjK",
        "故障": "fldCqzPNeL",
        "紧急程度": "fldRKoglXy",
    }
    questions = []
    for fname, fid_val in field_ids.items():
        cfg = DESIRED[fname]
        questions.append({
            "id": fid_val,
            "title": cfg["title"],
            "description": cfg["description"],
            "required": cfg["required"],
        })
    resp2 = requests.patch(root, headers=H, json={"questions": questions}, timeout=30)
    raw = resp2.text
    try:
        d2 = resp2.json()
        print("PATCH code:", d2.get("code"), "| msg:", str(d2.get("msg", ""))[:200])
        print("结果:", json.dumps(d2.get("data") or d2.get("error"), ensure_ascii=False)[:1000])
    except Exception:
        print("PATCH 非JSON响应:", raw[:300])
else:
    print("现有题目数:", len(items))
    for q in items:
        print("  -", q.get("title"), "| id:", q.get("id"), "| field_id:", q.get("field_id"))
    # 用题目 id 更新
    questions = []
    for q in items:
        fname = q.get("field_name") or q.get("title")
        cfg = DESIRED.get(fname)
        if not cfg:
            continue
        item = {"id": q["id"]}
        item.update(cfg)
        questions.append(item)
    resp2 = requests.patch(root, headers=H, json={"questions": questions}, timeout=30)
    try:
        d2 = resp2.json()
        print("PATCH code:", d2.get("code"), "| msg:", str(d2.get("msg", ""))[:200])
        print("结果:", json.dumps(d2.get("data") or d2.get("error"), ensure_ascii=False)[:1000])
    except Exception:
        print("PATCH 非JSON响应:", resp2.text[:300])
