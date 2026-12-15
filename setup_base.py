"""在新飞书租户里一键创建「售后工单分诊表」(Base + 8 字段 + 表单视图)。

用旧版 bitable/v1 API，适配已开通的 bitable:app 权限（无需 base:* 细分权限）。

前提：.env 填好你自己应用的 FEISHU_APP_ID / FEISHU_APP_SECRET，应用已开通
多维表格权限并发布。

脚本做的事：
  1. 换 tenant_access_token
  2. 复用或创建 Base「售后工单分诊表」
  3. 默认表改名 + 删默认字段 + 建 8 个字段
  4. 创建「工单提交表单」视图
  5. 写回 BASE_TOKEN / TABLE_ID 到 .env，供 write_ticket.py 使用

密钥只从 .env 读取，代码里没有明文。
"""
import os
import requests
from dotenv import load_dotenv, set_key

ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(ENV_PATH)

APP_ID = os.getenv("FEISHU_APP_ID")
APP_SECRET = os.getenv("FEISHU_APP_SECRET")
BASE_NAME = "售后工单分诊表"
TABLE_NAME = "工单"

# bitable/v1 字段类型：1=文本 3=单选 7=复选框 13=自动编号 1001=创建时间
# 注意：自动编号(type=13)的 property 格式在 v1 较特殊，先用文本建，跑通后再用 CLI 转换
FIELDS = [
    {"field_name": "客户", "type": 1},
    {"field_name": "工单ID", "type": 1},
    {"field_name": "型号", "type": 1},
    {"field_name": "故障", "type": 1},
    {"field_name": "紧急程度", "type": 3, "property": {"options": [
        {"name": "high"}, {"name": "medium"}, {"name": "low"},
    ]}},
    {"field_name": "在保", "type": 7},
    {"field_name": "状态", "type": 3, "property": {"options": [
        {"name": "待处理"}, {"name": "处理中"}, {"name": "已关闭"},
    ]}},
    {"field_name": "创建时间", "type": 1001},
]

API = "https://open.feishu.cn/open-apis/bitable/v1"


def check_credentials():
    if not APP_ID or not APP_SECRET or "这里" in APP_ID or "这里" in APP_SECRET:
        raise SystemExit(
            "× 凭证未填写。请先在 .env 里填好 FEISHU_APP_ID / FEISHU_APP_SECRET"
        )


def get_token():
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": APP_ID, "app_secret": APP_SECRET}, timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取 token 失败：{data.get('msg')}（code={data.get('code')}）")
    return data["tenant_access_token"]


def api(method, path, token, body=None, params=None):
    resp = requests.request(
        method, f"{API}{path}",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=body, params=params, timeout=30,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"{method} {path} HTTP {resp.status_code}：{resp.text[:400]}")
    data = resp.json()
    code = data.get("code")
    if code not in (None, 0):
        raise RuntimeError(f"{method} {path} 失败：{data.get('msg')}（code={code}）")
    return data.get("data", data)


def main():
    check_credentials()
    print("① 获取 tenant_access_token ...")
    token = get_token()
    print("   token 获取成功（已隐藏）")

    base_token = os.getenv("FEISHU_BASE_TOKEN", "").strip()
    if base_token:
        print(f"② 复用已有 Base：{base_token}")
    else:
        print(f"② 创建 Base「{BASE_NAME}」...")
        data = api("POST", "/apps", token, {"name": BASE_NAME})
        base_token = data.get("app") or data.get("app_token") or data.get("base_token")
        if not base_token:
            raise RuntimeError(f"建 Base 未返回 token，原始响应：{data}")
        print(f"   base_token = {base_token}")

    print("③ 查询表列表 ...")
    data = api("GET", f"/apps/{base_token}/tables", token, params={"page_size": 100})
    tables = data.get("items") or []
    if not tables:
        raise RuntimeError("Base 里没有表")
    table_id = tables[0].get("table_id")
    print(f"   默认 table_id = {table_id}")

    for extra in tables[1:]:
        extra_id = extra.get("table_id")
        try:
            api("DELETE", f"/apps/{base_token}/tables/{extra_id}", token)
            print(f"   - 清理多余表「{extra.get('name')}」")
        except Exception as exc:
            print(f"   ! 跳过清理：{str(exc)[:80]}")

    print(f"④ 默认表改名为「{TABLE_NAME}」...")
    try:
        api("PATCH", f"/apps/{base_token}/tables/{table_id}", token, {"name": TABLE_NAME})
    except Exception as exc:
        print(f"   ! 改名跳过（不影响功能）：{str(exc)[:80]}")

    print("⑤ 处理默认字段（主字段不能删，只能改名）...")
    fields_data = api("GET", f"/apps/{base_token}/tables/{table_id}/fields", token)
    default_fields = fields_data.get("items", [])
    for idx, fld in enumerate(default_fields):
        if idx == 0:
            if fld.get("field_name") == "客户":
                print("   主字段已是「客户」，跳过")
            else:
                api("PUT", f"/apps/{base_token}/tables/{table_id}/fields/{fld['field_id']}",
                    token, {"field_name": "客户", "type": 1})
                print("   主字段改名为「客户」")
        else:
            api("DELETE", f"/apps/{base_token}/tables/{table_id}/fields/{fld['field_id']}", token)
    print("   默认字段处理完")

    print("⑥ 建剩余字段（幂等，跳过已存在的）...")
    current = api("GET", f"/apps/{base_token}/tables/{table_id}/fields", token)
    existing_names = {f.get("field_name") for f in current.get("items", [])}
    for fld in FIELDS[1:]:
        if fld["field_name"] in existing_names:
            print(f"   = {fld['field_name']}（已存在，跳过）")
            continue
        api("POST", f"/apps/{base_token}/tables/{table_id}/fields", token, fld)
        print(f"   + {fld['field_name']}")

    print("⑦ 创建「工单提交表单」...")
    try:
        form = api("POST", f"/apps/{base_token}/tables/{table_id}/forms", token,
                   {"name": "工单提交表单"})
        print(f"   form_id = {form.get('form_id')}")
    except Exception as exc:
        print(f"   ! 表单创建跳过（可界面手动加）：{str(exc)[:100]}")

    print("⑧ 写回 .env 供 write_ticket.py 使用 ...")
    set_key(ENV_PATH, "FEISHU_BASE_TOKEN", base_token)
    set_key(ENV_PATH, "FEISHU_TABLE_ID", table_id)
    print("   .env 已更新 FEISHU_BASE_TOKEN / FEISHU_TABLE_ID")

    print("\n全部完成 ✅")
    print(f"表格链接：https://feishu.cn/base/{base_token}")


if __name__ == "__main__":
    main()
