"""SQL 三件套练习：SELECT / WHERE / GROUP BY
运行前先跑 init_db.py 生成 practice.db。
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("practice.db")
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()


def show(title, sql):
    print(f"\n=== {title} ===")
    print("SQL:", " ".join(sql.split()))
    rows = cur.execute(sql).fetchall()
    if not rows:
        print("(无结果)")
        return
    # 表头
    cols = rows[0].keys()
    print(" | ".join(f"{c:<14}" for c in cols))
    print("-" * (16 * len(cols)))
    for r in rows:
        print(" | ".join(f"{str(r[c]):<14}" for c in cols))
    print(f"-> 共 {len(rows)} 行")


# ---------- 一、SELECT：取什么列 ----------
show("① SELECT 基础：只看指定列", """
    SELECT customer, product_model, fault FROM tickets
""")

show("② SELECT DISTINCT：去重，看有哪些产品型号", """
    SELECT DISTINCT product_model FROM tickets
""")

show("③ SELECT + 别名 + 排序 + 限量", """
    SELECT customer AS 客户, urgency AS 紧急度, created_at AS 日期
    FROM tickets
    ORDER BY created_at DESC
    LIMIT 5
""")

# ---------- 二、WHERE：过滤什么行 ----------
show("④ WHERE 单条件：查所有 high 紧急工单", """
    SELECT customer, fault, urgency FROM tickets
    WHERE urgency = 'high'
""")

show("⑤ WHERE 多条件 AND：在保且高优先级", """
    SELECT customer, product_model, fault FROM tickets
    WHERE in_warranty = 1 AND urgency = 'high'
""")

show("⑥ WHERE + IN / OR：medium 或 low", """
    SELECT customer, urgency, status FROM tickets
    WHERE urgency IN ('medium', 'low')
""")

show("⑦ WHERE + LIKE： fault 里带'咨询'的", """
    SELECT customer, fault FROM tickets
    WHERE fault LIKE '%咨询%'
""")

# ---------- 三、GROUP BY：按什么分组统计 ----------
show("⑧ GROUP BY + COUNT：各紧急程度各有多少单", """
    SELECT urgency, COUNT(*) AS 工单数 FROM tickets
    GROUP BY urgency
    ORDER BY 工单数 DESC
""")

show("⑨ GROUP BY：各型号工单数 + 在保数", """
    SELECT product_model,
           COUNT(*) AS 工单数,
           SUM(in_warranty) AS 在保数
    FROM tickets
    GROUP BY product_model
    ORDER BY 工单数 DESC
""")

show("⑩ GROUP BY + HAVING：只要工单数>=3的型号", """
    SELECT product_model, COUNT(*) AS 工单数
    FROM tickets
    GROUP BY product_model
    HAVING COUNT(*) >= 3
""")

show("⑪ 综合：每人处理的高优先级工单数", """
    SELECT assignee, COUNT(*) AS 高优先级数
    FROM tickets
    WHERE urgency = 'high'
    GROUP BY assignee
    ORDER BY 高优先级数 DESC
""")

conn.close()
