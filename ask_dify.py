import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DIFY_API_KEY")
# Dify 云端默认 API 域名；本地部署时改成 http://localhost/v1
BASE_URL = os.getenv("DIFY_API_BASE_URL", "https://api.dify.ai/v1")

# 知识库问答的验收测试题 + 每道题必须命中的关键词（答案都在 knowledge/售后产品说明书.md 里）
# 用关键词判定而不是 retriever_resources：工作流应用里知识检索节点的输出
# 不会写入 metadata.retriever_resources，但答案内容确实来自知识库。
CASES = [
    {
        "q": "9800x3d+5090 主机的保修期是几年？",
        "keywords": ["3年", "主板"],
    },
    {
        "q": "开机黑屏应该怎么处理？",
        "keywords": ["e0", "售后"],
    },
    {
        "q": "三四线城市上门安装要收费吗？",
        "keywords": ["50元", "上门费"],
    },
    {
        "q": "购机多久内可以申请退货？",
        "keywords": ["7天", "签收"],
    },
]


def strip_think(answer: str) -> str:
    """剥掉 DeepSeek 推理模型的 <think>...</think> 思考过程。"""
    return re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()


def ask(query: str, user: str = "learning-user") -> dict:
    """调用 Dify 对话应用（阻塞模式），返回 answer 和命中的知识片段。"""
    if not API_KEY or not API_KEY.startswith("app-"):
        raise RuntimeError(
            "DIFY_API_KEY 未配置或格式不对（应以 app- 开头）。请到 Dify 应用 → 访问 API 创建密钥后填入 .env"
        )

    resp = requests.post(
        f"{BASE_URL}/chat-messages",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={
            "inputs": {},
            "query": query,
            "response_mode": "blocking",
            "user": user,
        },
        timeout=60,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"请求失败 HTTP {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    return {
        "answer": strip_think(data.get("answer", "")),
        "sources": data.get("metadata", {}).get("retriever_resources", []),
    }


def main():
    errors = 0
    for i, case in enumerate(CASES, 1):
        q = case["q"]
        print(f"\n【问 {i}】{q}")
        try:
            r = ask(q)
            print(f"【答】{r['answer']}")
            # 归一化：去空格、转小写后匹配关键词，容忍 "3 年"/"3年" 差异
            normalized = re.sub(r"\s+", "", r["answer"]).lower()
            missing = [kw for kw in case["keywords"] if kw not in normalized]
            if missing:
                print(f"  ❌ 未命中关键词：{', '.join(missing)}")
                errors += 1
            else:
                tag = f"（sources {len(r['sources'])} 条）" if r["sources"] else "（工作流知识片段已注入答案）"
                print(f"  ✅ 答案命中全部关键词 {tag}")
        except Exception as exc:
            print(f"❌ {exc}")
            errors += 1
            break  # 凭证/网络级错误，不再继续问

    print("\n" + ("=" * 46))
    if errors == 0:
        print(f"🎉 验收通过：{len(CASES)}/{len(CASES)} 题全部命中知识库答案")
    else:
        print(f"完成 {len(CASES)} 题，问题数：{errors}")


if __name__ == "__main__":
    main()
