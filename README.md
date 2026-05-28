<div align="center">

# 🦞 WebhookForge-CLI

**Lightweight Terminal Webhook Management & Message Routing Engine**

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-41%20Passed-brightgreen.svg)](tests/)
[![Zero Deps Core](https://img.shields.io/badge/Core-Zero_External_Deps-orange.svg)]()

> A powerful, zero-configuration webhook receiver and intelligent message router that runs entirely in your terminal. Receive, parse, transform, and forward webhooks with conditional routing, retry logic, and real-time monitoring.

</div>

---

<a id="english"></a>

## 🎉 About

**WebhookForge-CLI** is a lightweight, self-contained webhook management engine designed for developers who need a fast, reliable way to receive and route webhook payloads without deploying heavy infrastructure.

### 💡 Inspiration

Inspired by the webhook routing patterns found in modern API gateways and messaging platforms (like OpenWA's WhatsApp API gateway), WebhookForge-CLI distills the essential webhook management capabilities into a clean, terminal-native tool.

### 🌟 What Makes It Different

- **🎯 Zero External Dependencies for Core** — Runs with just Python standard library + minimal pip packages
- **🔀 Intelligent Conditional Routing** — Route messages based on headers, body content, HTTP methods, or JSON paths
- **🔄 Built-in Retry Engine** — Automatic retry with exponential backoff for failed forwards
- **📝 Jinja2 Template Transform** — Transform payloads before forwarding using familiar template syntax
- **📊 Real-time Monitoring** — Live stats, message history, and forwarding results at your fingertips
- **🔐 Secret Verification** — HMAC-based webhook signature verification out of the box

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 📌 **Multi-Endpoint Management** | Create and manage multiple webhook endpoints with custom paths and methods |
| 🔀 **Conditional Routing Rules** | Route based on `header_match`, `body_contains`, `method_match`, or `always` |
| 🔄 **Auto-Retry with Backoff** | Configurable retry count, delay, and timeout per route |
| 📝 **Payload Transformation** | Jinja2 templates to reshape payloads before forwarding |
| 📊 **Message History** | Full message log with deduplication via content hashing |
| 🧪 **Built-in Test Tool** | Send test webhooks directly from the CLI |
| ⚙️ **Flexible Configuration** | YAML-based config with sensible defaults |
| 🏥 **Health & Stats API** | Built-in `/health` and `/stats` endpoints |
| 🔐 **Secret Authentication** | Per-endpoint secret verification via headers |

---

## 🚀 Quick Start

### 📋 Prerequisites

- **Python 3.9+** (3.9, 3.10, 3.11, 3.12 supported)
- **pip** package manager

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/WebhookForge-CLI.git
cd WebhookForge-CLI

# Install dependencies
pip install -r requirements.txt

# Or install in development mode
pip install -e .
```

### 🏃 Running

```bash
# Initialize project (creates config & data directories)
webhookforge init

# Start the server
webhookforge serve

# Or with custom options
webhookforge serve --host 127.0.0.1 --port 8080 --debug
```

### ⚡ 5-Minute Setup

```bash
# 1. Create a webhook endpoint
webhookforge endpoint add -n "my-github-webhook" -p "/hook/github"

# 2. Add a forwarding route
webhookforge route add \
  -n "forward-to-slack" \
  -e <endpoint-id> \
  -t "https://hooks.slack.com/services/YOUR/WEBHOOK/URL" \
  -c "header_match" \
  -v "X-GitHub-Event=push"

# 3. Send a test webhook
webhookforge test -e <endpoint-id>

# 4. View received messages
webhookforge messages list

# 5. Check stats
webhookforge stats
```

---

## 📖 Detailed Usage Guide

### 📌 Endpoint Management

```bash
# Add an endpoint with auto-generated secret
webhookforge endpoint add -n "stripe-webhook" -p "/hook/stripe" -d "Stripe payment events"

# Add with custom secret and tags
webhookforge endpoint add -n "shopify" -p "/hook/shopify" -s "my_custom_secret" -t "ecommerce,payments"

# List all endpoints
webhookforge endpoint list

# Filter by status
webhookforge endpoint list --status active

# Show endpoint details
webhookforge endpoint info <endpoint-id>

# Toggle active/inactive
webhookforge endpoint toggle <endpoint-id>

# Remove an endpoint
webhookforge endpoint remove <endpoint-id>
```

### 🔀 Route Management

```bash
# Add a route that always forwards
webhookforge route add -n "log-all" -e <ep-id> -t "https://my-api.com/log"

# Add a conditional route (only forward push events)
webhookforge route add \
  -n "push-only" \
  -e <ep-id> \
  -t "https://my-api.com/push" \
  -c "header_match" \
  -v "X-GitHub-Event=push" \
  --priority 10

# Add a route with body transformation
webhookforge route add \
  -n "transformed" \
  -e <ep-id> \
  -t "https://my-api.com/events" \
  --template '{"event": "{{ headers.get("X-Event") }}", "data": {{ body | tojson }}}'

# List routes for an endpoint
webhookforge route list --endpoint <ep-id>

# Toggle a route
webhookforge route toggle <route-id>

# Remove a route
webhookforge route remove <route-id>
```

### 📨 Message Management

```bash
# List recent messages
webhookforge messages list

# Filter by endpoint and status
webhookforge messages list --endpoint <ep-id> --status forwarded

# Show message details (full headers, body, forward results)
webhookforge messages show <message-id>

# Export messages as JSON
webhookforge messages list --json

# Clear all messages
webhookforge messages clear --force
```

### 🧪 Testing

```bash
# Send default test payload
webhookforge test -e <endpoint-id>

# Send custom JSON payload
webhookforge test -e <endpoint-id> -d '{"event": "custom.test", "data": {"key": "value"}}'
```

### ⚙️ Configuration

```bash
# View current config
webhookforge config

# Show full config as JSON
webhookforge config --show

# Get a specific value
webhookforge config --key server.port

# Set a config value
webhookforge config --key server.port --value 8080
```

### 📊 Monitoring

```bash
# View system statistics
webhookforge stats

# Health check (when server is running)
curl http://localhost:9090/health

# Stats API
curl http://localhost:9090/stats
```

---

## 💡 Design Philosophy & Roadmap

### 🎨 Design Principles

1. **Terminal-First** — Everything works from the CLI, no GUI required
2. **Convention over Configuration** — Sensible defaults, configure only when needed
3. **Single Responsibility** — Each module handles one concern (storage, routing, serving)
4. **Fail Gracefully** — Failed forwards are queued for retry, never lost
5. **Observable** — Every message and forward result is logged and queryable

### 🗺️ Roadmap

- [ ] **v1.1** — SQLite storage backend option
- [ ] **v1.2** — WebSocket real-time message streaming
- [ ] **v1.3** — Web dashboard for monitoring
- [ ] **v2.0** — Plugin system for custom handlers
- [ ] **v2.1** — Distributed mode with Redis queue

---

## 📦 Packaging & Deployment

### As a Python Package

```bash
# Build
pip install build
python -m build

# Install from wheel
pip install dist/webhookforge_cli-1.0.0-py3-none-any.whl
```

### As a Docker Container

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 9090
CMD ["webhookforge", "serve", "--host", "0.0.0.0"]
```

```bash
docker build -t webhookforge .
docker run -p 9090:9090 -v ./data:/app/data webhookforge
```

### Systemd Service

```ini
[Unit]
Description=WebhookForge CLI Server
After=network.target

[Service]
Type=simple
User=webhookforge
WorkingDirectory=/opt/webhookforge
ExecStart=/usr/local/bin/webhookforge serve --host 127.0.0.1 --port 9090
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. 🍴 Fork the repository
2. 🌿 Create a feature branch (`git checkout -b feat/my-feature`)
3. ✅ Write tests for your changes
4. 📝 Commit with [Conventional Commits](https://www.conventionalcommits.org/) format
5. 🚀 Push and open a Pull Request

### Commit Format

```
feat: add new webhook endpoint feature
fix: resolve route matching bug
docs: update README installation guide
refactor: improve storage engine performance
test: add unit tests for forwarding engine
```

### Issue Guidelines

- 🐛 **Bug reports** — Include steps to reproduce, expected vs actual behavior
- 💡 **Feature requests** — Describe the use case and proposed solution
- ❓ **Questions** — Use GitHub Discussions

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<a id="简体中文"></a>

## 🎉 项目介绍

**WebhookForge-CLI** 是一款轻量级终端 Webhook 管理与消息路由引擎，专为需要快速、可靠地接收和转发 Webhook 负载的开发者设计。

### 💡 灵感来源

灵感来自现代 API 网关和消息平台（如 OpenWA 的 WhatsApp API 网关）中的 Webhook 路由模式，WebhookForge-CLI 将核心 Webhook 管理能力精炼为一个简洁的终端原生工具。

### 🌟 差异化亮点

- **🎯 核心零外部依赖** — 仅需 Python 标准库 + 最少量 pip 包即可运行
- **🔀 智能条件路由** — 基于请求头、请求体内容、HTTP 方法或 JSON 路径进行路由
- **🔄 内置重试引擎** — 失败转发自动重试，支持指数退避
- **📝 Jinja2 模板转换** — 使用熟悉的模板语法在转发前转换负载
- **📊 实时监控** — 实时统计、消息历史和转发结果一目了然
- **🔐 密钥验证** — 开箱即用的基于 HMAC 的 Webhook 签名验证

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📌 **多端点管理** | 创建和管理多个 Webhook 端点，支持自定义路径和方法 |
| 🔀 **条件路由规则** | 支持 `header_match`、`body_contains`、`method_match` 或 `always` 路由 |
| 🔄 **自动重试退避** | 每条路由可配置重试次数、延迟和超时 |
| 📝 **负载转换** | 使用 Jinja2 模板在转发前重塑负载 |
| 📊 **消息历史** | 通过内容哈希去重的完整消息日志 |
| 🧪 **内置测试工具** | 直接从 CLI 发送测试 Webhook |
| ⚙️ **灵活配置** | 基于 YAML 的配置，提供合理默认值 |
| 🏥 **健康与统计 API** | 内置 `/health` 和 `/stats` 端点 |
| 🔐 **密钥认证** | 通过请求头进行逐端点密钥验证 |

---

## 🚀 快速开始

### 📋 环境要求

- **Python 3.9+**（支持 3.9、3.10、3.11、3.12）
- **pip** 包管理器

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/WebhookForge-CLI.git
cd WebhookForge-CLI

# 安装依赖
pip install -r requirements.txt

# 或以开发模式安装
pip install -e .
```

### 🏃 启动运行

```bash
# 初始化项目（创建配置和数据目录）
webhookforge init

# 启动服务器
webhookforge serve

# 或使用自定义选项
webhookforge serve --host 127.0.0.1 --port 8080 --debug
```

### ⚡ 五分钟上手

```bash
# 1. 创建 Webhook 端点
webhookforge endpoint add -n "my-github-webhook" -p "/hook/github"

# 2. 添加转发路由
webhookforge route add \
  -n "forward-to-slack" \
  -e <端点ID> \
  -t "https://hooks.slack.com/services/YOUR/WEBHOOK/URL" \
  -c "header_match" \
  -v "X-GitHub-Event=push"

# 3. 发送测试 Webhook
webhookforge test -e <端点ID>

# 4. 查看收到的消息
webhookforge messages list

# 5. 查看统计信息
webhookforge stats
```

---

## 📖 详细使用指南

### 📌 端点管理

```bash
# 添加端点（自动生成密钥）
webhookforge endpoint add -n "stripe-webhook" -p "/hook/stripe" -d "Stripe 支付事件"

# 使用自定义密钥和标签添加
webhookforge endpoint add -n "shopify" -p "/hook/shopify" -s "my_custom_secret" -t "ecommerce,payments"

# 列出所有端点
webhookforge endpoint list

# 按状态筛选
webhookforge endpoint list --status active

# 查看端点详情
webhookforge endpoint info <端点ID>

# 切换启用/禁用状态
webhookforge endpoint toggle <端点ID>

# 删除端点
webhookforge endpoint remove <端点ID>
```

### 🔀 路由管理

```bash
# 添加始终转发的路由
webhookforge route add -n "log-all" -e <端点ID> -t "https://my-api.com/log"

# 添加条件路由（仅转发 push 事件）
webhookforge route add \
  -n "push-only" \
  -e <端点ID> \
  -t "https://my-api.com/push" \
  -c "header_match" \
  -v "X-GitHub-Event=push" \
  --priority 10

# 添加带负载转换的路由
webhookforge route add \
  -n "transformed" \
  -e <端点ID> \
  -t "https://my-api.com/events" \
  --template '{"event": "{{ headers.get("X-Event") }}", "data": {{ body | tojson }}}'

# 列出端点的路由
webhookforge route list --endpoint <端点ID>

# 切换路由状态
webhookforge route toggle <路由ID>

# 删除路由
webhookforge route remove <路由ID>
```

### 📨 消息管理

```bash
# 列出最近消息
webhookforge messages list

# 按端点和状态筛选
webhookforge messages list --endpoint <端点ID> --status forwarded

# 查看消息详情
webhookforge messages show <消息ID>

# 导出为 JSON
webhookforge messages list --json

# 清空所有消息
webhookforge messages clear --force
```

### 🧪 测试

```bash
# 发送默认测试负载
webhookforge test -e <端点ID>

# 发送自定义 JSON 负载
webhookforge test -e <端点ID> -d '{"event": "custom.test", "data": {"key": "value"}}'
```

### ⚙️ 配置管理

```bash
# 查看当前配置
webhookforge config

# 以 JSON 格式显示完整配置
webhookforge config --show

# 获取特定值
webhookforge config --key server.port

# 设置配置值
webhookforge config --key server.port --value 8080
```

### 📊 监控

```bash
# 查看系统统计
webhookforge stats

# 健康检查（服务器运行时）
curl http://localhost:9090/health

# 统计 API
curl http://localhost:9090/stats
```

---

## 💡 设计思路与迭代规划

### 🎨 设计原则

1. **终端优先** — 所有操作均可在 CLI 中完成，无需 GUI
2. **约定优于配置** — 合理的默认值，仅在需要时配置
3. **单一职责** — 每个模块只处理一个关注点（存储、路由、服务）
4. **优雅降级** — 失败的转发进入重试队列，永不丢失
5. **可观测** — 每条消息和转发结果都被记录和可查询

### 🗺️ 迭代规划

- [ ] **v1.1** — SQLite 存储后端选项
- [ ] **v1.2** — WebSocket 实时消息流
- [ ] **v1.3** — Web 监控面板
- [ ] **v2.0** — 自定义处理器插件系统
- [ ] **v2.1** — Redis 队列分布式模式

---

## 📦 打包与部署

### 作为 Python 包

```bash
# 构建
pip install build
python -m build

# 从 wheel 安装
pip install dist/webhookforge_cli-1.0.0-py3-none-any.whl
```

### 作为 Docker 容器

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 9090
CMD ["webhookforge", "serve", "--host", "0.0.0.0"]
```

```bash
docker build -t webhookforge .
docker run -p 9090:9090 -v ./data:/app/data webhookforge
```

### Systemd 服务

```ini
[Unit]
Description=WebhookForge CLI Server
After=network.target

[Service]
Type=simple
User=webhookforge
WorkingDirectory=/opt/webhookforge
ExecStart=/usr/local/bin/webhookforge serve --host 127.0.0.1 --port 9090
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. 🍴 Fork 本仓库
2. 🌿 创建功能分支 (`git checkout -b feat/my-feature`)
3. ✅ 为你的更改编写测试
4. 📝 使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式提交
5. 🚀 推送并创建 Pull Request

### 提交格式

```
feat: 新增 Webhook 端点功能
fix: 修复路由匹配 bug
docs: 更新 README 安装指南
refactor: 优化存储引擎性能
test: 添加转发引擎单元测试
```

### Issue 规范

- 🐛 **Bug 报告** — 包含复现步骤、预期与实际行为
- 💡 **功能请求** — 描述使用场景和提议方案
- ❓ **问题咨询** — 使用 GitHub Discussions

---

## 📄 开源协议

本项目基于 **MIT 协议** 开源 — 详见 [LICENSE](LICENSE) 文件。

---

<a id="繁體中文"></a>

## 🎉 專案介紹

**WebhookForge-CLI** 是一款輕量級終端 Webhook 管理與訊息路由引擎，專為需要快速、可靠地接收和轉發 Webhook 負載的開發者設計。

### 💡 靈感來源

靈感來自現代 API 閘道器和訊息平台（如 OpenWA 的 WhatsApp API 閘道器）中的 Webhook 路由模式，WebhookForge-CLI 將核心 Webhook 管理能力精煉為一個簡潔的終端原生工具。

### 🌟 差異化亮點

- **🎯 核心零外部依賴** — 僅需 Python 標準庫 + 最少量 pip 套件即可運行
- **🔀 智慧條件路由** — 基於請求頭、請求體內容、HTTP 方法或 JSON 路徑進行路由
- **🔄 內建重試引擎** — 失敗轉發自動重試，支援指數退避
- **📝 Jinja2 模板轉換** — 使用熟悉的模板語法在轉發前轉換負載
- **📊 即時監控** — 即時統計、訊息歷史和轉發結果一目了然
- **🔐 密鑰驗證** — 開箱即用的基於 HMAC 的 Webhook 簽章驗證

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 📌 **多端點管理** | 建立和管理多個 Webhook 端點，支援自訂路徑和方法 |
| 🔀 **條件路由規則** | 支援 `header_match`、`body_contains`、`method_match` 或 `always` 路由 |
| 🔄 **自動重試退避** | 每條路由可設定重試次數、延遲和逾時 |
| 📝 **負載轉換** | 使用 Jinja2 模板在轉發前重塑負載 |
| 📊 **訊息歷史** | 透過內容雜湊去重的完整訊息日誌 |
| 🧪 **內建測試工具** | 直接從 CLI 發送測試 Webhook |
| ⚙️ **靈活配置** | 基於 YAML 的配置，提供合理預設值 |
| 🏥 **健康與統計 API** | 內建 `/health` 和 `/stats` 端點 |
| 🔐 **密鑰認證** | 透過請求頭進行逐端點密鑰驗證 |

---

## 🚀 快速開始

### 📋 環境需求

- **Python 3.9+**（支援 3.9、3.10、3.11、3.12）
- **pip** 套件管理器

### 📦 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/WebhookForge-CLI.git
cd WebhookForge-CLI

# 安裝依賴
pip install -r requirements.txt

# 或以開發模式安裝
pip install -e .
```

### 🏃 啟動運行

```bash
# 初始化專案（建立配置和資料目錄）
webhookforge init

# 啟動伺服器
webhookforge serve

# 或使用自訂選項
webhookforge serve --host 127.0.0.1 --port 8080 --debug
```

### ⚡ 五分鐘上手

```bash
# 1. 建立 Webhook 端點
webhookforge endpoint add -n "my-github-webhook" -p "/hook/github"

# 2. 新增轉發路由
webhookforge route add \
  -n "forward-to-slack" \
  -e <端點ID> \
  -t "https://hooks.slack.com/services/YOUR/WEBHOOK/URL" \
  -c "header_match" \
  -v "X-GitHub-Event=push"

# 3. 發送測試 Webhook
webhookforge test -e <端點ID>

# 4. 查看收到的訊息
webhookforge messages list

# 5. 查看統計資訊
webhookforge stats
```

---

## 📖 詳細使用指南

### 📌 端點管理

```bash
# 新增端點（自動產生密鑰）
webhookforge endpoint add -n "stripe-webhook" -p "/hook/stripe" -d "Stripe 支付事件"

# 使用自訂密鑰和標籤新增
webhookforge endpoint add -n "shopify" -p "/hook/shopify" -s "my_custom_secret" -t "ecommerce,payments"

# 列出所有端點
webhookforge endpoint list

# 按狀態篩選
webhookforge endpoint list --status active

# 查看端點詳情
webhookforge endpoint info <端點ID>

# 切換啟用/停用狀態
webhookforge endpoint toggle <端點ID>

# 刪除端點
webhookforge endpoint remove <端點ID>
```

### 🔀 路由管理

```bash
# 新增始終轉發的路由
webhookforge route add -n "log-all" -e <端點ID> -t "https://my-api.com/log"

# 新增條件路由（僅轉發 push 事件）
webhookforge route add \
  -n "push-only" \
  -e <端點ID> \
  -t "https://my-api.com/push" \
  -c "header_match" \
  -v "X-GitHub-Event=push" \
  --priority 10

# 新增帶負載轉換的路由
webhookforge route add \
  -n "transformed" \
  -e <端點ID> \
  -t "https://my-api.com/events" \
  --template '{"event": "{{ headers.get("X-Event") }}", "data": {{ body | tojson }}}'

# 列出端點的路由
webhookforge route list --endpoint <端點ID>

# 切換路由狀態
webhookforge route toggle <路由ID>

# 刪除路由
webhookforge route remove <路由ID>
```

### 📨 訊息管理

```bash
# 列出最近訊息
webhookforge messages list

# 按端點和狀態篩選
webhookforge messages list --endpoint <端點ID> --status forwarded

# 查看訊息詳情
webhookforge messages show <訊息ID>

# 匯出為 JSON
webhookforge messages list --json

# 清空所有訊息
webhookforge messages clear --force
```

### 🧪 測試

```bash
# 發送預設測試負載
webhookforge test -e <端點ID>

# 發送自訂 JSON 負載
webhookforge test -e <端點ID> -d '{"event": "custom.test", "data": {"key": "value"}}'
```

### ⚙️ 配置管理

```bash
# 查看當前配置
webhookforge config

# 以 JSON 格式顯示完整配置
webhookforge config --show

# 取得特定值
webhookforge config --key server.port

# 設定配置值
webhookforge config --key server.port --value 8080
```

### 📊 監控

```bash
# 查看系統統計
webhookforge stats

# 健康檢查（伺服器運行時）
curl http://localhost:9090/health

# 統計 API
curl http://localhost:9090/stats
```

---

## 💡 設計思路與迭代規劃

### 🎨 設計原則

1. **終端優先** — 所有操作均可透過 CLI 完成，無需 GUI
2. **約定優於配置** — 合理的預設值，僅在需要時配置
3. **單一職責** — 每個模組只處理一個關注點（儲存、路由、服務）
4. **優雅降級** — 失敗的轉發進入重試佇列，永不遺失
5. **可觀測** — 每條訊息和轉發結果都被記錄和可查詢

### 🗺️ 迭代規劃

- [ ] **v1.1** — SQLite 儲存後端選項
- [ ] **v1.2** — WebSocket 即時訊息流
- [ ] **v1.3** — Web 監控面板
- [ ] **v2.0** — 自訂處理器外掛系統
- [ ] **v2.1** — Redis 佇列分散式模式

---

## 📦 打包與部署

### 作為 Python 套件

```bash
# 建構
pip install build
python -m build

# 從 wheel 安裝
pip install dist/webhookforge_cli-1.0.0-py3-none-any.whl
```

### 作為 Docker 容器

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 9090
CMD ["webhookforge", "serve", "--host", "0.0.0.0"]
```

```bash
docker build -t webhookforge .
docker run -p 9090:9090 -v ./data:/app/data webhookforge
```

### Systemd 服務

```ini
[Unit]
Description=WebhookForge CLI Server
After=network.target

[Service]
Type=simple
User=webhookforge
WorkingDirectory=/opt/webhookforge
ExecStart=/usr/local/bin/webhookforge serve --host 127.0.0.1 --port 9090
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. 🍴 Fork 本倉庫
2. 🌿 建立功能分支 (`git checkout -b feat/my-feature`)
3. ✅ 為你的變更撰寫測試
4. 📝 使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式提交
5. 🚀 推送並建立 Pull Request

### 提交格式

```
feat: 新增 Webhook 端點功能
fix: 修復路由匹配 bug
docs: 更新 README 安裝指南
refactor: 優化儲存引擎效能
test: 新增轉發引擎單元測試
```

### Issue 規範

- 🐛 **Bug 回報** — 包含重現步驟、預期與實際行為
- 💡 **功能請求** — 描述使用場景和提議方案
- ❓ **問題諮詢** — 使用 GitHub Discussions

---

## 📄 開源協議

本專案基於 **MIT 協議** 開源 — 詳見 [LICENSE](LICENSE) 檔案。
