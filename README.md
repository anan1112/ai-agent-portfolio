# AI 智能体应用开发 · 求职作品集

> 两个可运行的 AI 智能体落地作品：**售后工单自动分诊系统**（作品①）+ **产品知识库智能问答**（作品②）。
> 覆盖从 Prompt 工程、Python API、SQL、飞书多维表，到 n8n 工作流编排、Dify RAG 知识库的完整技术链。

---

## 作品一览

| | 作品① 售后工单自动分诊 | 作品② 产品知识库智能问答 |
|---|---|---|
| **解决什么** | 客户工单进来后自动抽取字段、入库分诊、紧急工单加急 | 基于产品说明书回答售后问题，不给瞎编的答案 |
| **核心技术** | DeepSeek API + n8n + 飞书多维表 + IF 分支 | Dify + RAG 知识库 + Embedding 检索 |
| **入口** | n8n Webhook / `e2e_demo.py` | Dify 对话应用 / `ask_dify.py` |
| **状态** | ✅ 已跑通（high/low 双分支） | ✅ 已跑通（4/4 验收题） |

---

## 端到端链路（两个作品如何串起来）

```
客户工单文本
   │
   ├─ ① DeepSeek 抽取结构化 JSON      ← Prompt 工程 / API 调用
   │     customer / model / fault / urgency / in_warranty
   │
   ├─ ② 写入飞书「售后工单分诊表」      ← 自动化 / 数据存储
   │     工单ID 自动编号 + 单选 + 复选框
   │
   ├─ ③ 按故障检索 Dify 知识库          ← RAG / 知识检索（作品②）
   │     返回基于说明书的处理方案
   │
   └─ ④ 汇总处理建议 + 紧急度路由       ← 工作流编排 / IF 分支
         high → 转人工加急群；low → 常规队列
```

作品①是这套链路的 n8n 工业级实现（Webhook 触发、可并发、双分支通知）；
作品②是其中知识库能力的独立呈现（也可单独对外问答）。
`e2e_demo.py` 把两者在一个 Python 入口里复现，便于演示。

### 运行实拍（真实终端输出）

以下截图均由 `gen_demo_images.py` 抓取脚本**真实运行输出**生成，非手工编造：

**① 工单结构化抽取 —— 3/3 通过**

![工单抽取演示](docs/demo-1-extract.svg)

**② 端到端集成 —— 抽取→知识库→紧急路由**

![端到端演示](docs/demo-2-e2e.svg)

**③ Dify 知识库问答 —— 4/4 命中说明书原文**

![知识库问答演示](docs/demo-3-dify.svg)

> 重新生成演示图：`python gen_demo_images.py`（会重新跑三个脚本并刷新截图）。

---

## 快速开始

### 1. 安装依赖

```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash
pip install requests python-dotenv
```

### 2. 配置密钥

复制 `.env.example` 为 `.env`，填入你自己的 DeepSeek / 飞书 / Dify 密钥。
`.env` 已被 `.gitignore` 忽略，绝不会上传。

### 3. 运行演示

```bash
# Step 4：最小 API 闭环
python call_ai.py

# Step 5：工单抽取（3 条用例）
python extract_ticket.py

# Step 6：SQL 分组统计练习
python init_db.py && python sql_practice.py

# Step 8：抽取 + 写飞书
python write_ticket.py

# Step 11：Dify 知识库问答（4 条验收）
python ask_dify.py

# Step 12：端到端集成（不写飞书的安全演示）
python e2e_demo.py --no-write
```

### 4. n8n 工作流（作品①）

```bash
bash start_n8n.sh        # 启动 n8n（localhost:5678）
bash import_workflows.sh # 导入 step9/step10 工作流
```

工作流 JSON 在 `n8n-workflows/`，密钥全部用 `$env` 引用，无明文。

---

## 目录结构

```
.
├── README.md                  # 本文件
├── PORTFOLIO.md               # 作品集深挖文档（架构/亮点/踩坑/面试话术）
├── DEMO_SCRIPT.md             # 3 分钟录屏分镜脚本（台词+操作+检查清单）
├── .env.example               # 密钥配置模板（无真实密钥）
├── call_ai.py                 # Step4 最小 API 闭环
├── extract_ticket.py          # Step5 工单结构化抽取（核心提示词）
├── init_db.py / sql_practice.py / practice.db   # Step6 SQL 练习
├── setup_base.py / config_form.py / write_ticket.py  # Step7-8 飞书建表/配置/写入
├── build_workflows.py         # 生成 n8n 工作流 JSON
├── n8n-workflows/             # step9_basic.json / step10_full.json（作品①）
├── knowledge/                 # 售后产品说明书.md（作品②知识库素材）
├── ask_dify.py                # Step11 知识库问答验收（4/4 通过）
├── e2e_demo.py                # Step12 端到端集成演示
└── start_n8n.sh / import_workflows.sh / test_workflows.py   # n8n 辅助脚本
```

---

## 技术亮点

- **一份提示词三处复用**：最终版工单抽取提示词同时用在 Python、n8n、Dify，保证全链路字段一致。
- **结构化输出**：`response_format=json_object` + 容错解析，兼容模型套代码块的情况。
- **真实业务集成**：飞书多维表自动编号、单选、复选框、表单视图全打通；单选传字符串适配 v1 API。
- **RAG 落地**：Dify 知识库 + bge-m3 embedding，4 道验收题全命中说明书原文。
- **工程规范**：密钥全部走环境变量，工作流 JSON 无明文，`.gitignore` 拦截所有敏感残留。

详细的技术决策、踩坑记录和面试讲法见 [PORTFOLIO.md](PORTFOLIO.md)。
3 分钟录屏的分镜台词与操作指引见 [DEMO_SCRIPT.md](DEMO_SCRIPT.md)。
