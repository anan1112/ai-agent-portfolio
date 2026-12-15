"""Step 12 端到端集成：把作品①和作品②串成一条完整业务闭环。

链路（一份工单从进入到给出处理建议）：
    客户工单文本
      -> ① DeepSeek 抽取结构化 JSON        (extract_ticket.extract)
      -> ② 写入飞书「售后工单分诊表」        (write_ticket)
      -> ③ 按故障/型号去 Dify 知识库查处理方案 (ask_dify.ask)
      -> ④ 汇总成一份客服处理建议（含紧急度路由）

作品① = n8n 里的 ①②③④（Webhook→AI→写表→IF 紧急通知）
作品② = Dify 知识库问答 ③
本脚本把两者在同一个 Python 入口里复现，方便演示和录屏。

用法：
    python e2e_demo.py                       # 用默认工单跑完整链路
    python e2e_demo.py "客户张三反馈..."      # 自定义工单
    python e2e_demo.py --no-write            # 只抽取+问答，不写飞书（安全演示）
"""
import json
import sys

from dotenv import load_dotenv

from extract_ticket import extract
from ask_dify import ask
from write_ticket import (
    get_tenant_access_token,
    write_record,
    FEISHU_APP_ID,
    FEISHU_APP_SECRET,
)

load_dotenv()

URGENCY_LABEL = {"high": "🔴 高（需立即处理）", "medium": "🟠 中（近期处理）", "low": "🟢 低（可延后）"}

DEFAULT_TICKET = (
    "客户王伟反馈，刚买的 9800x3d+5090 主机开机反复自动重启，"
    "明天上午就要用来投标，非常着急，还在保修期内。"
)


def build_kb_query(ticket_json: dict) -> str:
    """把结构化工单转成知识库检索问题：优先问故障，其次问型号保修。"""
    fault = ticket_json.get("fault", "")
    model = ticket_json.get("product_model", "未知")
    if fault and fault != "未知":
        return f"{fault}应该怎么处理？"
    if model and model != "未知":
        return f"{model} 的保修期是几年？"
    return "售后服务政策是什么？"


def run(ticket: str, write: bool = True) -> dict:
    print("=" * 68)
    print("端到端集成演示：客户工单 → 分诊 → 知识库 → 处理建议")
    print("=" * 68)
    print(f"\n📥 原始工单：{ticket}\n")

    # ① 结构化抽取
    print("① DeepSeek 抽取结构化工单...")
    ticket_json = extract(ticket)
    print("   ", json.dumps(ticket_json, ensure_ascii=False))

    # ② 写飞书分诊表
    record_id = "（演示模式，未写入）"
    if write:
        print("② 写入飞书「售后工单分诊表」...")
        try:
            token = get_tenant_access_token(FEISHU_APP_ID, FEISHU_APP_SECRET)
            record_id = write_record(token, ticket_json)
            print(f"    写入成功，record_id = {record_id}")
        except Exception as exc:
            record_id = f"（写入失败：{exc}）"
            print("    ", record_id)
    else:
        print("② 跳过写表（--no-write）")

    # ③ 知识库问答
    q = build_kb_query(ticket_json)
    print(f"③ 检索 Dify 知识库：{q}")
    try:
        kb = ask(q)
        kb_answer = kb["answer"]
        print("    知识库答复：", kb_answer.replace("\n", " ")[:200])
    except Exception as exc:
        kb_answer = f"（知识库查询失败：{exc}）"
        print("    ", kb_answer)

    # ④ 汇总处理建议
    urgency = ticket_json.get("urgency", "low")
    warranty = "在保" if ticket_json.get("in_warranty") else "过保/未知"
    print("\n④ 汇总处理建议：")
    print("   " + "-" * 60)
    print(f"   客户     ：{ticket_json.get('customer', '未知')}")
    print(f"   型号     ：{ticket_json.get('product_model', '未知')}")
    print(f"   故障     ：{ticket_json.get('fault', '未知')}")
    print(f"   紧急程度 ：{URGENCY_LABEL.get(urgency, urgency)}")
    print(f"   保修状态 ：{warranty}")
    print(f"   飞书记录 ：{record_id}")
    print(f"   知识库建议：{kb_answer}")
    route = "立即转人工加急群" if urgency == "high" else "进入常规工单队列"
    print(f"   路由动作 ：{route}")
    print("   " + "-" * 60)

    return {
        "ticket": ticket,
        "ticket_json": ticket_json,
        "record_id": record_id,
        "kb_query": q,
        "kb_answer": kb_answer,
        "route": route,
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    no_write = "--no-write" in args
    custom = [a for a in args if not a.startswith("--")]
    ticket = custom[0] if custom else DEFAULT_TICKET
    result = run(ticket, write=not no_write)
    print(f"\n✅ 端到端链路完成，路由动作：{result['route']}")
