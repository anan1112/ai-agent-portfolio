#!/bin/bash
# 把两个工作流导入 n8n（在 n8n 启动前或启动后均可）
cd "$(dirname "$0")"
set -a
source .env
set +a
export N8N_USER_MANAGEMENT_DISABLED=true
export N8N_DIAGNOSTICS_ENABLED=false

echo "导入 Step 9 基础工作流 ..."
./node_modules/.bin/n8n import:workflow --input=./n8n-workflows/step9_basic.json
echo "导入 Step 10 完整工作流（作品①）..."
./node_modules/.bin/n8n import:workflow --input=./n8n-workflows/step10_full.json
echo "导入完成。启动 n8n 后可在控制台看到两个工作流。"
