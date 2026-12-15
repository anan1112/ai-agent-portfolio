import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("practice.db")

# 幂等：每次运行都重建表，方便反复练习
with sqlite3.connect(DB_PATH) as conn:
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS tickets")
    cur.execute("""
        CREATE TABLE tickets (
            id           INTEGER PRIMARY KEY,
            customer     TEXT    NOT NULL,
            product_model TEXT,
            fault        TEXT,
            urgency      TEXT,
            in_warranty  INTEGER,   -- 1=在保, 0=过保
            status       TEXT,
            assignee     TEXT,
            created_at   TEXT
        )
    """)

    rows = [
        (1,  "王伟", "X200",           "开机黑屏",     "high",   1, "处理中", "张伟", "2026-12-01"),
        (2,  "陈",   "9800x3d+5090",   "主机有点卡",   "low",    0, "待处理", "李娜", "2026-12-01"),
        (3,  "未知", "未知",           "咨询上门安装", "low",    0, "已关闭", "张伟", "2026-12-02"),
        (4,  "刘洋", "MacBook Pro",    "电池鼓包",     "high",   1, "处理中", "王强", "2026-12-02"),
        (5,  "赵敏", "X200",           "频繁死机",     "medium", 1, "待处理", "李娜", "2026-12-03"),
        (6,  "孙浩", "9800x3d+5090",   "开机无反应",   "high",   0, "处理中", "张伟", "2026-12-03"),
        (7,  "周倩", "ThinkPad",       "屏幕花屏",     "medium", 1, "已关闭", "王强", "2026-12-04"),
        (8,  "吴磊", "X200",           "系统蓝屏",     "high",   1, "处理中", "李娜", "2026-12-04"),
        (9,  "郑爽", "MacBook Pro",    "咨询保修政策", "low",    0, "已关闭", "张伟", "2026-12-05"),
        (10, "冯刚", "ThinkPad",       "键盘失灵",     "medium", 0, "待处理", "王强", "2026-12-05"),
        (11, "蒋雯", "9800x3d+5090",   "散热噪音大",   "low",    1, "已关闭", "李娜", "2026-12-06"),
        (12, "韩雪", "X200",           "无法开机",     "medium", 1, "处理中", "张伟", "2026-12-06"),
        (13, "杨帆", "MacBook Pro",    "充电故障",     "medium", 1, "待处理", "王强", "2026-12-07"),
        (14, "朱琳", "ThinkPad",       "咨询升级",     "low",    0, "已关闭", "李娜", "2026-12-07"),
        (15, "秦明", "9800x3d+5090",   "玩游戏卡顿",   "low",    0, "处理中", "张伟", "2026-12-08"),
    ]
    cur.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()

print(f"数据库已初始化：{DB_PATH}")
print(f"共插入 {len(rows)} 条工单记录")
