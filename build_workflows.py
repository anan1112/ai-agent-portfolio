# -*- coding: utf-8 -*-
"""生成 n8n 工作流 JSON（Step 9 基础 / Step 10 完整）。
密钥走 $env 环境变量引用，JSON 文件不含明文，可安全提交 GitHub。
"""
import json, os

OUT_DIR = r"D:\ai-agent-learning\n8n-workflows"
os.makedirs(OUT_DIR, exist_ok=True)

# 学习包最终版提示词（核心资产，Step 10 复用）
PROMPT_TEMPLATE = """【角色】
你是电脑售后客服工单信息抽取助手，负责从客户工单描述中准确提取关键信息，并严格按指定 JSON 格式输出。
【任务】
请阅读下方"输入工单"内容，抽取并输出以下字段：
1. customer：客户姓名，只填姓名本身，不带"客户""先生/女士"等称呼；未提及则填"未知"。
2. product_model：产品型号或配置，保留原始写法，如"9800x3d+5090"；未提及则填"未知"。
3. fault：故障现象或咨询事项，用简短短语概括；若为咨询类且无故障描述，填写咨询事项，如"咨询保修政策"；未提及则填"未知"。
4. urgency：紧急程度，只能输出 high、medium、low 之一。
5. in_warranty：是否在保修期内，只能输出 true 或 false。
【约束】
- urgency 判断规则：
- high：今天/明天要用、立即、很着急、重要会议、业务中断、时间压力极大；
- medium：近期几天内需要处理、一般着急、影响部分使用；
- low：无明确时间压力、咨询类、可延后处理、"不着急"。
- in_warranty 判断规则：
- 明确写"保修期内/在保/可保修"输出 true；
- 明确写"已过保修期/过保/不在保修范围"输出 false；
- 若仅咨询保修政策、未明确是否在保，默认输出 false；
- 若出现"刚买不久但已过保"等矛盾，以工单中明确的保修结论为准；仍无法判断时默认输出 false。
- 只输出 JSON，不要输出解释、前后缀、Markdown 代码块。
- JSON 必须合法，字段名和字段顺序固定如下，布尔值不要加引号。
【输出格式】
{
"customer": "安安",
"product_model": "9800x3d+5090",
"fault": "开机反复自动重启",
"urgency": "high",
"in_warranty": false
}
【输入工单】
"""


def js_template(prompt):
    """把提示词放进 JS 模板字符串，转义反引号与 ${ 。"""
    return prompt.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")


# ---------- Step 9 基础工作流 ----------
build_prompt_code_9 = """const body = $json.body || {};
const ticket = body.ticket || body['工单'] || body.text || JSON.stringify(body);
const prompt = `%s` + ticket;
return [{ json: { prompt, ticket } }];
""" % js_template(PROMPT_TEMPLATE)

step9 = {
    "name": "Step9-工单AI抽取-基础",
    "nodes": [
        {
            "parameters": {
                "httpMethod": "POST",
                "path": "ticket-basic",
                "responseMode": "responseNode",
                "options": {}
            },
            "id": "wp-step9-001",
            "name": "Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2.1,
            "position": [240, 300],
            "webhookId": "ticket-basic-hook"
        },
        {
            "parameters": {"jsCode": build_prompt_code_9},
            "id": "code-step9-prompt",
            "name": "Build Prompt",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [460, 300]
        },
        {
            "parameters": {
                "method": "POST",
                "url": "https://api.deepseek.com/chat/completions",
                "sendHeaders": True,
                "headerParameters": {"parameters": [
                    {"name": "Authorization", "value": "=Bearer {{ $env.DEEPSEEK_API_KEY }}"},
                    {"name": "Content-Type", "value": "application/json"}
                ]},
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify({ model: 'deepseek-v4-flash', messages: [{ role: 'user', content: $json.prompt }], response_format: { type: 'json_object' }, stream: false }) }}",
                "options": {}
            },
            "id": "http-step9-ai",
            "name": "DeepSeek AI",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [680, 300]
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ { reply: $json.choices[0].message.content } }}",
                "options": {}
            },
            "id": "resp-step9-001",
            "name": "Respond",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [900, 300]
        }
    ],
    "connections": {
        "Webhook": {"main": [[{"node": "Build Prompt", "type": "main", "index": 0}]]},
        "Build Prompt": {"main": [[{"node": "DeepSeek AI", "type": "main", "index": 0}]]},
        "DeepSeek AI": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]}
    },
    "settings": {"executionOrder": "v1"}
}

# ---------- Step 10 完整工作流 ----------
build_prompt_code_10 = build_prompt_code_9  # 复用同一份提示词

parse_code = """const raw = $json.choices[0].message.content;
let cleaned = raw.trim().replace(/^```(?:json)?\\s*/i, '').replace(/\\s*```$/, '').trim();
let d;
try { d = JSON.parse(cleaned); }
catch (e) { d = {}; }
const urgency = ['high','medium','low'].includes(d.urgency) ? d.urgency : 'low';
const parsed = {
  customer: d.customer || '未知',
  product_model: d.product_model || '未知',
  fault: d.fault || '未知',
  urgency: urgency,
  in_warranty: d.in_warranty === true,
  raw: raw
};
// 预先把飞书写入请求体序列化成字符串，避免 HTTP 节点表达式里嵌套中文键名
const feishuBody = JSON.stringify({ fields: {
  '客户': parsed.customer,
  '型号': parsed.product_model,
  '故障': parsed.fault,
  '紧急程度': parsed.urgency,
  '在保': parsed.in_warranty
}});
return [{ json: Object.assign(parsed, { feishuBody: feishuBody }) }];
"""

# 用 Code 节点直接调飞书 API，绕开 HTTP 节点对 jsonBody 表达式的严格校验
write_code = """const ticket = $json;
// 1) 换 tenant_access_token
const tokenResp = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
  body: { app_id: $env.FEISHU_APP_ID, app_secret: $env.FEISHU_APP_SECRET },
  json: true,
});
const token = tokenResp.tenant_access_token;
if (!token) throw new Error('获取飞书 token 失败: ' + JSON.stringify(tokenResp));
// 2) 写入多维表
const writeResp = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://open.feishu.cn/open-apis/bitable/v1/apps/' + $env.FEISHU_BASE_TOKEN + '/tables/' + $env.FEISHU_TABLE_ID + '/records',
  headers: { Authorization: 'Bearer ' + token },
  body: { fields: {
    '客户': ticket.customer,
    '型号': ticket.product_model,
    '故障': ticket.fault,
    '紧急程度': ticket.urgency,
    '在保': ticket.in_warranty
  } },
  json: true,
});
return [{ json: {
  customer: ticket.customer,
  urgency: ticket.urgency,
  fault: ticket.fault,
  in_warranty: ticket.in_warranty,
  writeCode: writeResp.code,
  recordId: (writeResp.data && writeResp.data.record && writeResp.data.record.record_id) || ''
}}];
"""

step10 = {
    "name": "Step10-售后工单智能分诊-作品1",
    "nodes": [
        {
            "parameters": {
                "httpMethod": "POST",
                "path": "ticket-intake-v2",
                "responseMode": "responseNode",
                "options": {}
            },
            "id": "wp-step10-001",
            "name": "Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 2.1,
            "position": [160, 300],
            "webhookId": "ticket-intake-hook-v2"
        },
        {
            "parameters": {"jsCode": build_prompt_code_10},
            "id": "code-step10-prompt",
            "name": "Build Prompt",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [380, 300]
        },
        {
            "parameters": {
                "method": "POST",
                "url": "https://api.deepseek.com/chat/completions",
                "sendHeaders": True,
                "headerParameters": {"parameters": [
                    {"name": "Authorization", "value": "=Bearer {{ $env.DEEPSEEK_API_KEY }}"},
                    {"name": "Content-Type", "value": "application/json"}
                ]},
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": "={{ JSON.stringify({ model: 'deepseek-v4-flash', messages: [{ role: 'user', content: $json.prompt }], response_format: { type: 'json_object' }, stream: false }) }}",
                "options": {}
            },
            "id": "http-step10-ai",
            "name": "DeepSeek AI",
            "type": "n8n-nodes-base.httpRequest",
            "typeVersion": 4.2,
            "position": [600, 300]
        },
        {
            "parameters": {"jsCode": parse_code},
            "id": "code-step10-parse",
            "name": "Parse JSON",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [820, 300]
        },
        {
            "parameters": {"jsCode": write_code},
            "id": "code-step10-write",
            "name": "Write to Feishu",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1040, 300]
        },
        {
            "parameters": {
                "conditions": {
                    "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                    "conditions": [{
                        "id": "cond-urgent",
                        "leftValue": "={{ $json.urgency }}",
                        "rightValue": "high",
                        "operator": {"type": "string", "operation": "equals", "singleValue": True}
                    }],
                    "combinator": "and"
                },
                "options": {}
            },
            "id": "if-step10-urgent",
            "name": "IF Urgent",
            "type": "n8n-nodes-base.if",
            "typeVersion": 2.2,
            "position": [1480, 300]
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ { status: '已写入飞书', notify: '🔴 高优先级工单，请立即处理', recordId: $json.recordId, data: { customer: $json.customer, urgency: $json.urgency, fault: $json.fault, in_warranty: $json.in_warranty } } }}",
                "options": {}
            },
            "id": "resp-step10-urgent",
            "name": "Respond Urgent",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [1700, 220]
        },
        {
            "parameters": {
                "respondWith": "json",
                "responseBody": "={{ { status: '已写入飞书', notify: '🟢 常规工单，已进入分诊表', recordId: $json.recordId, data: { customer: $json.customer, urgency: $json.urgency, fault: $json.fault, in_warranty: $json.in_warranty } } }}",
                "options": {}
            },
            "id": "resp-step10-normal",
            "name": "Respond Normal",
            "type": "n8n-nodes-base.respondToWebhook",
            "typeVersion": 1.1,
            "position": [1700, 400]
        }
    ],
    "connections": {
        "Webhook": {"main": [[{"node": "Build Prompt", "type": "main", "index": 0}]]},
        "Build Prompt": {"main": [[{"node": "DeepSeek AI", "type": "main", "index": 0}]]},
        "DeepSeek AI": {"main": [[{"node": "Parse JSON", "type": "main", "index": 0}]]},
        "Parse JSON": {"main": [[{"node": "Write to Feishu", "type": "main", "index": 0}]]},
        "Write to Feishu": {"main": [[{"node": "IF Urgent", "type": "main", "index": 0}]]},
        "IF Urgent": {"main": [
            [{"node": "Respond Urgent", "type": "main", "index": 0}],
            [{"node": "Respond Normal", "type": "main", "index": 0}]
        ]}
    },
    "settings": {"executionOrder": "v1"}
}

for name, wf in [("step9_basic.json", step9), ("step10_full.json", step10)]:
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)
    print(f"已生成: {path} ({len(wf['nodes'])} 个节点)")
