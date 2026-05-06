# FinMind - 多智能体股票分析与定时推送

FinMind 是一个面向 **A 股 / 港股 / 美股** 的自动化股票研究助手。它把多智能体分析、行情数据获取、定时任务、报告沉淀和多渠道通知整合到一个可本地运行、也可托管在 GitHub Actions 的轻量系统里。

你可以把它当作「每天自动跑的投研助理」：收盘后按自选股列表拉取数据，调用多种投资风格的智能体生成观点，再把结果推送到企业微信、飞书、Telegram、Discord、邮件或自定义 Webhook。

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Quality Checks](https://img.shields.io/badge/CI-Quality%20Checks-2088FF?logo=github-actions&logoColor=white)](.github/workflows/quality.yml)
[![Daily Workflow](https://img.shields.io/badge/Workflow-Daily%20Analysis-6f42c1?logo=github-actions&logoColor=white)](.github/workflows/daily_analysis.yml)

## 项目特点

| 特点 | 说明 |
| --- | --- |
| **多智能体投研视角** | 支持并行名投顾模式与多空辩论模式，不只给单一结论，而是输出不同投资框架下的观点与风险。 |
| **覆盖多市场数据** | 面向 A 股 / 港股 / 美股，已接入 `efinance`、`akshare`、`yfinance`，并预留 Tushare、Longbridge 等扩展入口。 |
| **自动化定时运行** | 可通过 GitHub Actions 在工作日收盘后自动分析，无需本地电脑常驻；Secrets 预检会提前提示缺失配置。 |
| **多渠道推送** | 分析结果可推送到企业微信、飞书、Telegram、Discord、邮件、钉钉或自定义 Webhook。 |
| **可审计、可沉淀** | 支持 Markdown 报告、数据库存储、workflow artifact 上传，方便复盘、回测和长期跟踪。 |
| **工程化可维护** | 提供 CLI、测试、ruff、CI、Alembic 基线迁移与可编辑安装，适合二次开发和持续迭代。 |

## 快速导航

|   |   |   |
|---|---|---|
| [30 秒快速开始](#30-秒快速开始) | [GitHub Secrets 配置](#github-secrets-配置) | [CLI 常用命令](#cli-常用命令) |
| [项目特点](#项目特点) | [核心能力](#核心能力) | [架构与项目结构](#架构与项目结构) |
| [配置详解](#配置详解) | [验证与排障](#验证与排障) | [开发与贡献](#开发与贡献) |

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

| Secret | 何时必填 | 说明 | 如何获取 |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | `LLM_PROVIDER=openai`（默认） | OpenAI 调用密钥 | [创建 API Key](https://platform.openai.com/api-keys) |
| `ANTHROPIC_API_KEY` | `LLM_PROVIDER=anthropic` | Anthropic 调用密钥 | [Console 密钥](https://console.anthropic.com/settings/keys) |
| `GOOGLE_API_KEY` | `LLM_PROVIDER=google` | Google AI（Gemini 等）密钥 | [AI Studio 获取密钥](https://aistudio.google.com/apikey) |

> 若 `LLM_PROVIDER` 为自定义值，请至少配置以下**之一**：`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` / `LITELLM_API_KEY`（获取方式见上表与下表「LiteLLM」行）。

### 推荐（实用）

| Secret | 推荐原因 | 如何获取 / 参考 |
| --- | --- | --- |
| `LLM_PROVIDER` | 显式指定模型供应商，避免默认值歧义 | 文本值，无密钥；与上表厂商密钥对应 |
| `QUICK_MODEL` | 轻量分析成本与速度（默认 `gpt-4.1-mini`） | 见所选用供应商的模型列表（如 [OpenAI 模型](https://platform.openai.com/docs/models)） |
| `DEEP_MODEL` | 深度分析质量（默认 `gpt-4.1`） | 同上 |
| `LITELLM_MODEL` | LiteLLM 路由模型，影响市场综述等 | [支持的模型与供应商](https://docs.litellm.ai/docs/providers) |
| `LITELLM_API_KEY` | 使用 LiteLLM 代理/路由时建议配置 | [LiteLLM 密钥与环境变量](https://docs.litellm.ai/docs/set_keys) |
| `STOCK_LIST` | 定时任务默认 A 股列表（如 `600519,000858,300750`） | 自填代码，逗号分隔 |
| `US_STOCK_LIST` | 手动美股任务默认列表（如 `AAPL,MSFT,NVDA`） | 自填代码，逗号分隔 |

### 可选（增强，不阻断主流程）

#### 搜索与扩展数据

| Secret | 作用 | 如何获取 |
| --- | --- | --- |
| `TAVILY_API_KEY` | 新闻检索增强（缺失时降级） | [Tavily Dashboard](https://app.tavily.com/) · [文档](https://docs.tavily.com/) |
| `SERPAPI_API_KEY` | 扩展搜索 | [管理 API Key](https://serpapi.com/manage-api-key) |
| `TUSHARE_TOKEN` | 扩展 A 股数据源 | [接口文档 · token](https://tushare.pro/document/1?doc_id=13) |
| `LONGBRIDGE_APP_KEY` | Longbridge OpenAPI 应用 | [申请 OpenAPI（含 App Key/Secret）](https://open.longbridge.com/docs/how-to-get-api-key) |
| `LONGBRIDGE_APP_SECRET` | 与 App Key 配对 | 同上（控制台一并下发） |
| `LONGBRIDGE_ACCESS_TOKEN` | 访问令牌 | [鉴权与令牌](https://open.longbridge.com/docs)（按控制台引导生成） |

#### 通知渠道

| Secret | 作用 | 如何获取 |
| --- | --- | --- |
| `WECOM_WEBHOOK_URL` | 企业微信群机器人推送 | [群机器人 Webhook 说明](https://developer.work.weixin.qq.com/document/path/91770) |
| `FEISHU_APP_ID` / `FEISHU_APP_SECRET` / `FEISHU_CHAT_ID` | 飞书应用机器人推送（三项需配齐） | [5 分钟接入机器人](https://open.feishu.cn/document/home/develop-a-bot-in-5-minutes/introduction) · [术语与凭证](https://open.feishu.cn/document/ukTMukTMukTM/ukTM5UjL5ETO14SOxkTN/terminology) |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | Telegram 推送（两项需配齐） | [Bot 接入教程](https://core.telegram.org/bots/tutorial) · [Bot API](https://core.telegram.org/bots/api) |
| `DISCORD_WEBHOOK_URL` | Discord 频道 Webhook 推送 | [Webhook 简介](https://support.discord.com/hc/en-us/articles/228383668-Intro-to-Webhooks) |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `EMAIL_RECEIVERS` | 通过 SMTP 发邮件 | 使用邮箱服务商提供的 SMTP 参数；示例：[Gmail/Workspace](https://support.google.com/mail/answer/7126229) · [QQ 邮箱](https://service.mail.qq.com/cgi-bin/help?subtype=1&id=28&no=1001256) |
| `DINGTALK_WEBHOOK_URL` / `DINGTALK_SECRET` | 钉钉自定义机器人（`DINGTALK_SECRET` 可选） | [自定义机器人接入](https://open.dingtalk.com/document/orgapp/custom-robot-access) |
| `CUSTOM_WEBHOOK_URL` | 任意可 POST 的接收地址 | 自建服务或第三方聚合；约定与 workflow 中 payload 一致即可 |

### 最小可跑示例

定时跑通至少需要 **`STOCK_LIST`**，以及 **与 `LLM_PROVIDER` 对应的模型密钥**（未配置 `LLM_PROVIDER` 时 workflow 视为 `openai`，与 `.github/workflows/daily_analysis.yml` 的 preflight 一致）：

| `LLM_PROVIDER`（可省略） | 除 `STOCK_LIST` 外至少再配 |
| --- | --- |
| 省略或 `openai` | `OPENAI_API_KEY` |
| `anthropic` | `ANTHROPIC_API_KEY` |
| `google` | `GOOGLE_API_KEY` |
| 其它自定义值 | `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GOOGLE_API_KEY` / `LITELLM_API_KEY` 中**任选一个** |

建议同时显式设置 `LLM_PROVIDER`，并把 `QUICK_MODEL`、`DEEP_MODEL` 改成该厂商下真实存在的模型名，避免默认 OpenAI 模型名与当前供应商不一致。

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

# 回测：基于历史 AI 分析记录
python main.py backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31

# 回测：多股票组合
python main.py backtest --tickers "600519,000858,300750" --start 2024-01-01 --end 2024-12-31

# 回测：CSV 输入 + Markdown 报告
python main.py backtest --signals-file ./examples/signals.csv --prices-file ./examples/prices.csv --output markdown --output-dir ./results/backtests

# 查询一次分析/回测运行状态
python main.py run-status analysis_20260506_101500_abcd1234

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

- 回测：默认读取本地 `analysis_records` 历史信号；也可以通过 `--signals-file` 和 `--prices-file` 导入 CSV。
- LLM：`LLM_PROVIDER`、`QUICK_MODEL`、`DEEP_MODEL`、`OPENAI_API_KEY`
- 数据源：`TUSHARE_TOKEN`、`LONGBRIDGE_APP_KEY`（扩展可选）
- 推送：企业微信/飞书/Telegram/Discord/邮件/钉钉/Webhook 对应变量
- 数据库：`DATABASE_URL`（默认 `sqlite:///finmind.db`）
- 调度：`SCHEDULE_ENABLED`、`STOCK_LIST`

每次 `analyze`、`market-review` 和 `backtest` 运行都会尽量写入 `run_records`，记录输入参数、脱敏后的模型配置、输出摘要和失败原因。分析报告末尾包含“运行审计”章节，便于排查数据源、模型配置和回测信号来源。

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

欢迎提交 PR，一起完善数据源、智能体、报告格式、通知渠道和自动化流程。详细说明见 [参与贡献](CONTRIBUTING.md)。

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

## ⚠️ 免责声明

本项目仅供学习和研究使用，不构成任何投资建议。股市有风险，投资需谨慎。作者不对使用本项目产生的任何损失负责。