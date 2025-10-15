# Cloud Agent Starter (AWS + LangGraph + Slack)

> 最小可用骨架：一个在 **AWS EC2** 上运行的“自部署 Agent”，用 **LangGraph** 实现长流程编排；通过 **Slack**（Socket Mode）和你手机保持沟通；通过 **AWS Systems Manager Run Command** 远程在服务器上 **安全执行命令**。

## 一览图
```
手机( Slack )
    ⇅ app_mentions / 按钮交互
Agent（本仓库，Python）
    ├─ LangGraph：规划→执行→评估→人审中断(Interrupts)
    ├─ 工具：
    │   ├─ Slack 通知/审批 (Block Kit)
    │   └─ AWS SSM RunCommand：在 EC2 上以受控方式执行命令
    └─ 持久化：默认 SQLite（可切 Postgres）
EC2（Amazon Linux，已装 SSM Agent）
    └─ Docker（可选：gVisor/runsc 沙箱）
```

> **安全与费用**：强烈建议先在 AWS 里开启 **Budgets** 和 **Cost Anomaly Detection**，并给 Agent 所用的 IAM 角色加 **Permission Boundary** / 组织层面的 **SCP** 限定能力，避免自动化误操作造成费用和风险。

---

## 1) 先决条件

- 一个 AWS 账号（已开通 MFA）。
- 你的 Slack 工作区（可安装自研 App）。
- 本机或 EC2 上安装：Python 3.11+、Docker（可选）、`awscli`、`git`。

> **请勿** 在任何聊天里分享你的 **信用卡、账号或密钥**。你只需在各自官网/控制台中自行输入；我会给你“逐步、可复制粘贴”的指令。

---

## 2) 在 AWS 上准备一台 EC2（最小化）

1. 登录 AWS 控制台 → EC2 → 启动实例：
   - AMI：Amazon Linux 2023（含 SSM Agent）。
   - 实例类型：t3.small（可改）。
   - 网络：默认 VPC 的公有子网即可。
   - **IAM 角色**：新建并附加 `AmazonSSMManagedInstanceCore` 托管策略；再添加一条自定义策略允许本机调用 SSM `SendCommand`（示例见下文）。
   - 安全组：**不要暴露 22 端口**；仅允许出站。
   - 用户数据（可选）：安装 docker。
2. 进入 **Billing**：创建 **Budget**、打开 **Cost Anomaly Detection**（邮件/SNS 告警）。
3. （可选，组织场景）通过 **SCP/Permission Boundary** 限定该实例角色仅可做“低风险操作”。

> 实例 ID 记下来，后面会写进 `.env` 的 `AGENT_INSTANCE_ID`。

---

## 3) 创建 Slack App（Socket Mode，手机可直接用 Slack）

- 访问 https://api.slack.com/apps → Create New App → From scratch。
- 打开 **Socket Mode**，生成 **App-Level Token (`xapp-...`)**（需要 `connections:write`）。
- 在 **OAuth & Permissions** 添加 Bot Scopes（最小集）：
  - `app_mentions:read`, `chat:write`, `channels:history`（或只在 DM 用则加 `im:history`）。
- **Install App** 到你的工作区，获取 **Bot Token (`xoxb-...`)**。
- 在你的手机 Slack 中 @ 这个 Bot 试发一条消息。

---

## 4) 本地运行（或放到 EC2 上跑）

```bash
# 1) 克隆/解压本仓库
cd cloud-agent-starter

# 2) 准备 Python 依赖（建议用 venv）
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3) 复制 .env.example 并填写
cp .env.example .env
# 编辑 .env 填入：SLACK_BOT_TOKEN, SLACK_APP_TOKEN, OPENAI_API_KEY, AWS_REGION, AGENT_INSTANCE_ID

# 4) 启动
python -m app.main
```

> 初次启动后，在 Slack 里 @ 你的 Bot 发：`/goal 搭个“数字货币分析”服务` 试试。

---

## 5) 关键能力一览

- **LangGraph 人审中断（Interrupts）**：任何“花钱/高风险”步骤都会弹出 Slack 审批卡片（按钮或 Modal），点“批准”后才继续。
- **受控命令执行**（SSM RunCommand）：所有 shell 操作都通过 AWS SSM 在 EC2 上跑，不暴露 SSH，自动采集日志与退出码。
- **可扩展工具箱**：在 `app/tools/` 下新增 Python 函数即可变成 Agent 的“工具”。
- **持久化**：默认 SQLite，也可以切到 Postgres（LangGraph Checkpointer）。

---

## 6) 自定义与部署

- **Docker 运行**  
  ```bash
  docker compose up --build
  ```
- **持久化切 Postgres**：见 `app/graph.py` 里的注释，换成 Postgres Checkpointer。
- **安全强化**：
  - 为 EC2 放在私有子网 + 加 VPC 端点（S3/DynamoDB）以降低 NAT 费用。
  - 给实例角色加 **Permission Boundary**，并在组织层加 **SCP**（阻断 `ec2:RunInstances`、`ec2:CreateNatGateway` 等）。
  - 关键操作都启用人审中断（已内置）。

---

## 7) 示例：数字货币分析服务（模板）

- 定时（EventBridge/Scheduler 或 cron）抓取公开资讯/研报 RSS/API，落盘到 S3/本地。
- LLM 做主题聚类与要点提取，生成日报草稿。
- 触发“人审”卡片：你可以在 Slack 上微调主题或风险偏好。
- 通过 Slack 发送“摘要 + 亮点 + 风险点 +（非投资建议）”。

> **合规提醒**：输出仅供信息参考，不构成投资建议。请自行判断并承担风险。

---

## 8) 下一步

- [ ] 开通 EventBridge Scheduler，按你的时区每晚触发日报。
- [ ] 增加 Twilio/WhatsApp 渠道（可选）。
- [ ] 将“部署网站”变成一个工具（Nginx + Flask/FastAPI + Docker 一键脚本），由 Agent 触发搭建与回滚。
- [ ] 加沙箱（gVisor/runsc）增强命令隔离。
