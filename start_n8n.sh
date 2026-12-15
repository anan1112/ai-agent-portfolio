#!/bin/bash
# 启动 n8n，并从 .env 加载密钥供工作流 $env 引用
cd "$(dirname "$0")"
set -a
source .env
set +a

# 基础配置
export N8N_USER_MANAGEMENT_DISABLED=true      # 跳过首次注册向导
export N8N_DIAGNOSTICS_ENABLED=false
export N8N_VERSION_NOTIFICATIONS_ENABLED=false
export N8N_BLOCK_ENV_ACCESS_IN_NODE=false     # 允许节点表达式用 $env 读密钥
export DB_SQLITE_POOL_SIZE=4
export WEBHOOK_URL=http://localhost:5678/
export N8N_PORT=5678

echo "启动 n8n ... 控制台地址: http://localhost:5678"
exec ./node_modules/.bin/n8n start
