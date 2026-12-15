"""Step 8: 抽取工单 JSON -> 自动写入飞书多维表（作品①的关键一半）

链路：工单文本 -> DeepSeek 抽取 -> JSON -> 飞书 tenant_access_token -> 写入多维表

凭证全部放 .env，代码里没有明文密钥。见文件末尾 .env 需要新增的三项。
"""
import os
import requests
from dotenv import load_dotenv
from extract_ticket import extract

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET")
BASE_TOKEN = os.getenv("FEISHU_BASE_TOKEN", "R7Cmb14ElaXWaosmU9gcVEqgngf")
TABLE_ID = os.getenv("FEISHU_TABLE_ID", "tbl0vhOqzpee8FTt")


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """用自建应用的 App ID/Secret 换取租户访问令牌（有效期 2 小时）。"""
    resp = requests.post(
        "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
        json={"app_id": app_id, "app_secret": app_secret},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取 token 失败：{data.get('msg')}（code={data.get('code')}）")
    return data["tenant_access_token"]


def write_record(token: str, ticket_json: dict) -> str:
    """把抽取结果写入多维表，返回新建记录的 record_id。

    字段映射（对应表结构）：
      customer      -> 客户（文本）
      product_model -> 型号（文本）
      fault         -> 故障（文本）
      urgency       -> 紧急程度（单选，数组）
      in_warranty   -> 在保（复选框，布尔）
    创建时间/工单ID/状态由飞书自动生成或取默认值。
    """
    fields = {
        "客户": ticket_json.get("customer", "未知"),
        "型号": ticket_json.get("product_model", "未知"),
        "故障": ticket_json.get("fault", "未知"),
        "紧急程度": ticket_json.get("urgency", "low"),  # v1 单选传字符串，不是数组
        "在保": bool(ticket_json.get("in_warranty", False)),
    }
    # 用 bitable/v1 API，适配已开通的 bitable:app 权限
    url = (
        f"https://open.feishu.cn/open-apis/bitable/v1/apps/{BASE_TOKEN}"
        f"/tables/{TABLE_ID}/records"
    )
    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"fields": fields},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("code") not in (None, 0):
        raise RuntimeError(f"写入失败：{data.get('msg')}（code={data.get('code')}）")
    payload = data.get("data", data)
    record = payload.get("record", {})
    return record.get("record_id", "（已写入，未返回 record_id）")


if __name__ == "__main__":
    ticket = "客户林晓反馈，刚买的 X200 笔记本开机蓝屏，明天上午客户要 demo，非常着急，还在保修期内。"

    print("① 抽取工单...")
    result = extract(ticket)
    print("   抽取结果：", result)

    print("② 获取飞书 token...")
    token = get_tenant_access_token(FEISHU_APP_ID, FEISHU_APP_SECRET)
    print("   token 获取成功（已隐藏）")

    print("③ 写入多维表...")
    record_id = write_record(token, result)
    print("   写入成功，record_id =", record_id)
    print("完整链路跑通 ✅")
