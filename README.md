# FinMind - 多智能体股票分析与定时推送

FinMind 是一个面向 A 股 / 港股 / 美股的多智能体股票分析系统。  
你可以用它做单次分析，也可以通过 GitHub Actions + Secrets 配置实现自动定时分析与通知推送。

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Quality Checks](https://img.shields.io/badge/CI-Quality%20Checks-2088FF?logo=github-actions&logoColor=white)](.github/workflows/quality.yml)
[![Daily Workflow](https://img.shields.io/badge/Workflow-Daily%20Analysis-6f42c1?logo=github-actions&logoColor=white)](.github/workflows/daily_analysis.yml)

## 快速导航

|   |   |   |
|---|---|---|
| [30 秒快速开始](#30-秒快速开始) | [GitHub Secrets 配置](#github-secrets-配置) | [CLI 常用命令](#cli-常用命令) |
| [核心能力](#核心能力) | [架构与项目结构](#架构与项目结构) | [配置详解](#配置详解) |
| [验证与排障](#验证与排障) | [开发与贡献](#开发与贡献) | [更新日志](#更新日志精简) |

## 核心能力

- **分析能力**
  - 并行名投顾模式（巴菲特/芒格/彼得林奇/凯西伍德等）
  - 辩论式深度模式（多空研究员 + 风险辩论）
- **数据能力**
  - 已实现：`efinance`、`akshare`、`yfinance`
  - 预留扩展：`tushare`、`baostock`、`pytdx`、`longbridge`
- **推送能力**
  - 企业微信、飞书、Telegram、Discord、邮件、钉钉、自定义 Webhook
- **自动化能力**
  - GitHub Actions 定时分析（工作日 15:30）
  - 报告与数据库 artifact 自动上传

## 30 秒快速开始

### 路径 A：本地运行（最小路径）

```bash
pip install -e ".[dev]"
cp .env.example .env
# 编辑 .env 填入 OPENAI_API_KEY
python main.py analyze 600519 --mode parallel --no-notify
```

### 路径 B：GitHub Actions 定时（无本地常驻）

1. 在仓库 `Settings -> Secrets and variables -> Actions` 配置 Secret
2. 手动触发 `.github/workflows/daily_analysis.yml` 验证
3. 配置通过后，工作日北京时间 15:30 自动执行

> 提示：workflow 已内置 `Secrets preflight`，缺少必需项会直接失败并提示缺失键名。

## GitHub Secrets 配置

### 必填（阻断运行）

| Secret | 何时必填 | 说明 |
|---|---|
| `OPENAI_API_KEY` | `LLM_PROVIDER=openai`（默认） | OpenAI API Key |
| `ANTHROPIC_API_KEY` | `LLM_PROVIDER=anthropic` | Anthropic API Key |
| `GOOGLE_API_KEY` | `LLM_PROVIDER=google` | Google API Key |

> 如果你把 `LLM_PROVIDER` 设为其他值（自定义 provider），请至少保证以下四者之一存在：  
> `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` / `LITELLM_API_KEY`

### 推荐（实用）

| Secret | 推荐原因 |
|---|---|
| `LLM_PROVIDER` | 显式指定模型供应商，避免默认值歧义 |
| `QUICK_MODEL` | 控制轻量分析成本与速度（默认 `gpt-4.1-mini`） |
| `DEEP_MODEL` | 控制深度分析质量（默认 `gpt-4.1`） |
| `LITELLM_MODEL` | 控制 LiteLLM 调用模型，影响市场综述等任务 |
| `LITELLM_API_KEY` | 使用 LiteLLM 路由时建议配置 |
| `STOCK_LIST` | 定时任务默认股票列表（如 `600519,000858,300750`） |
| `US_STOCK_LIST` | 手动触发美股任务时的默认列表（如 `AAPL,MSFT,NVDA`） |

### 可选（增强，不阻断主流程）

#### 搜索与扩展数据

| Secret | 作用 |
|---|---|
| `TAVILY_API_KEY` | 新闻检索增强（缺失时仅降级） |
| `SERPAPI_API_KEY` | 扩展搜索支持 |
| `TUSHARE_TOKEN` | 扩展 A 股数据源 |
| `LONGBRIDGE_APP_KEY` | 扩展港美股数据源 |
| `LONGBRIDGE_APP_SECRET` | Longbridge 鉴权 |
| `LONGBRIDGE_ACCESS_TOKEN` | Longbridge 访问令牌 |

#### 通知渠道

| Secret | 作用 |
|---|---|
| `WECOM_WEBHOOK_URL` | 企业微信机器人推送 |
| `FEISHU_APP_ID` / `FEISHU_APP_SECRET` / `FEISHU_CHAT_ID` | 飞书推送（三项需配齐） |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | Telegram 推送（两项需配齐） |
| `DISCORD_WEBHOOK_URL` | Discord 推送 |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `EMAIL_RECEIVERS` | 邮件推送 |
| `DINGTALK_WEBHOOK_URL` / `DINGTALK_SECRET` | 钉钉推送（secret 可选） |
| `CUSTOM_WEBHOOK_URL` | 自定义 webhook 推送 |

### 最小可跑示例

只配置这两项即可开始定时运行：

- `OPENAI_API_KEY`
- `STOCK_LIST`

> 说明：  
> - 可选项缺失不会阻断主流程，workflow 会输出 warning。  
> - 通知渠道变量不完整时，只会影响对应渠道，不影响主分析任务。  
> - 变量名必须与 `.github/workflows/daily_analysis.yml` 完全一致（区分大小写）。

## CLI 常用命令

```bash
# 单股分析（并行）
python main.py analyze 600519 --mode parallel

# 单股分析（辩论）
python main.py analyze 600519 --mode debate

# 多股分析 + 保存 markdown
python main.py analyze "600519,000858,300750" --output markdown --output-dir ./results

# 推送通知
python main.py analyze 600519 --notify

# 市场综述
python main.py market-review --markets CN --notify

# 回测
python main.py backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31

# 自选股
python main.py watchlist add 600519 --market CN --tags "白酒,消费"
python main.py watchlist list

# 本地调度执行一次
python main.py schedule --run-once --markets CN
```

## 架构与项目结构

### 架构视图

```text
Entry Layer (CLI / GitHub Actions)
        ↓
AnalysisPipeline
        ↓
AnalysisEngine (parallel / debate)
        ↓
LLM Layer (LangChain + LiteLLM)
        ↓
Data Layer (efinance / akshare / yfinance)
        ↓
Storage (SQLAlchemy + Alembic)
        ↓
Notification (multi-channel)
```

### 目录概览

```text
.
├── agents/          # 多智能体逻辑（并行/辩论）
├── backtest/        # 回测引擎
├── data/            # 数据层与 fetchers
├── llm/             # LangChain / LiteLLM 客户端
├── notification/    # 推送通道与分发
├── pipeline/        # 分析流水线
├── scheduler/       # 调度逻辑
├── storage/         # ORM 与 repository
├── tests/           # 测试
├── main.py          # CLI 入口
└── pyproject.toml   # 依赖与打包配置
```

## 配置详解

### 运行配置（`config.py` + `.env`）

- LLM：`LLM_PROVIDER`、`QUICK_MODEL`、`DEEP_MODEL`、`OPENAI_API_KEY`
- 数据源：`TUSHARE_TOKEN`、`LONGBRIDGE_APP_KEY`（扩展可选）
- 推送：企业微信/飞书/Telegram/Discord/邮件/钉钉/Webhook 对应变量
- 数据库：`DATABASE_URL`（默认 `sqlite:///finmind.db`）
- 调度：`SCHEDULE_ENABLED`、`STOCK_LIST`

### Workflow 配置（`.github/workflows/daily_analysis.yml`）

- `schedule`: 工作日 `cron: '30 7 * * 1-5'`（北京时间 15:30）
- `workflow_dispatch`: 支持 `tickers`、`mode`、`markets`、`force_run`、`notify`
- `Secrets preflight`: 执行前校验必需密钥
- `Runtime configuration summary`: 打印配置状态（不泄露 secret 值）

## 验证与排障

### 一键验证

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest tests/ -v --tb=short
```

### 常见问题

- **`pip install -e ".[dev]"` 失败**
  - 已在 `pyproject.toml` 显式声明包发现规则，请确认使用 Python 3.10+
- **GitHub Actions 任务启动即失败**
  - 检查 `Secrets preflight` 日志，补齐必需 secret（通常是 provider 对应 API key）
- **任务跑完但没通知**
  - 通知渠道变量可能未配置完整（例如飞书需要 `APP_ID + APP_SECRET + CHAT_ID`）
- **本地分析正常，CI 不稳定**
  - 优先对齐 `LLM_PROVIDER` 和模型配置，避免本地/CI 使用不同 provider

## 开发与贡献

### 本地开发建议

```bash
python -m pip install -e ".[dev]"
python -m pytest tests/ -q
python -m ruff check .
```

### 提交前检查

- 核对 README 中命令是否可执行
- 核对 README 的 Secrets 名称与 workflow 一致
- 若修改 workflow，同步更新 README 对应章节

## 更新日志（精简）

- `2026-04-04`
  - 新增 CI 全量质量门禁（ruff + full pytest）
  - 增加 Alembic 基线迁移
  - 修复缓存与测试稳定性问题，`67` 项测试全通过
  - 定时任务新增 Secrets 预检与运行配置摘要
- 更早变更请查看提交历史与 Releases

## License

MIT License
