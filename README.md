# FinMind - 融合多智能体的智能股票助手

FinMind 是一个基于多智能体架构的智能股票分析系统，面向 A 股/港股/美股的研究、分析与自动化执行。

## 核心特性

- **双模式 Agent 分析**：名投顾并行模式（巴菲特/芒格/彼得·林奇/凯西·伍德等）+ 辩论式深度模式（多空研究员 + 风险辩论）
- **多数据源自动切换**：已实现 efinance / akshare / yfinance（A股/港股/美股）
- **混合 LLM 策略**：LangChain（Agent 编排）+ LiteLLM（日常推送，支持故障转移）
- **7 渠道推送**：企业微信 / 飞书 / Telegram / Discord / 邮件 / 钉钉 / 自定义 Webhook
- **BM25 情景记忆**：辩论模式基于历史情境改进决策质量
- **回测引擎**：基于历史分析记录验证策略有效性
- **GitHub Actions 定时调度**：云端自动运行，无需本地常驻

## 快速开始

### 1. 安装依赖

```bash
pip install -e ".[dev]"
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入 API Keys
```

### 3. 使用 CLI

```bash
# 单股分析（并行名投顾模式）
python main.py analyze 600519

# 多股批量分析
python main.py analyze "600519,000858,300750" --mode parallel

# 辩论式深度分析
python main.py analyze 600519 --mode debate

# 指定分析师
python main.py analyze 600519 --analysts "warren_buffett,fundamentals,technicals"

# 推送通知
python main.py analyze 600519 --notify

# 保存 Markdown 报告
python main.py analyze 600519 --output markdown --output-dir ./results

# 市场综述
python main.py market-review --markets CN --notify

# 策略回测
python main.py backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31

# 自选股管理
python main.py watchlist add 600519 --market CN --tags "白酒,消费"
python main.py watchlist list

# 定时调度（一次性执行）
python main.py schedule --run-once --markets CN
```

## 架构

```
Entry Layer (CLI / GitHub Actions)
         ↓
   AnalysisPipeline
         ↓
   AnalysisEngine
    ├── parallel mode (LangGraph)
    │   ├── warren_buffett / charlie_munger / peter_lynch / cathie_wood
    │   ├── fundamentals / technicals / sentiment
    │   ├── risk_manager
    │   └── portfolio_manager → FinalDecision
    └── debate mode (LangGraph)
        ├── analysts (market/news/sentiment/fundamentals)
        ├── bull_researcher ↔ bear_researcher (N rounds)
        ├── research_manager
        ├── trader
        ├── risk (aggressive/neutral/conservative)
        └── portfolio_manager → FinalDecision
         ↓
   LLM Layer (LangChain Quick/Deep + LiteLLM)
         ↓
   Data Layer (efinance / akshare / yfinance)
         ↓
   Storage (SQLAlchemy + SQLite/PostgreSQL)
         ↓
   Notification (WeChat/Feishu/Telegram/Discord/Email/DingTalk/Webhook)
```

## GitHub Actions 自动定时

在仓库 Settings → Secrets 中配置以下 Secrets：

| Secret | 说明 |
|--------|------|
| `OPENAI_API_KEY` | OpenAI API Key |
| `STOCK_LIST` | 股票列表（如 `600519,000858`） |
| `WECOM_WEBHOOK_URL` | 企业微信 Webhook（可选） |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Token（可选） |
| `TELEGRAM_CHAT_ID` | Telegram Chat ID（可选） |

配置完成后，每个工作日北京时间 15:30 自动分析，也可在 Actions 页面手动触发。

## 项目结构

```
.
├── config.py                            # 全局配置
├── agents/
│   ├── common/                          # 共享数据结构、信号聚合、BM25 记忆
│   ├── parallel/                        # 并行式 Agent 
│   ├── debate/                          # 辩论式深度 Agent 
│   └── engine.py                        # 统一分析引擎
├── llm/                                 # LangChain + LiteLLM 客户端
├── data/                                # 数据源适配器
│   └── fetchers/                        # efinance / akshare / yfinance
├── storage/                             # SQLAlchemy ORM + Repository
├── notification/                        # 多渠道推送
├── pipeline/                            # 分析流水线
├── scheduler/                           # 定时调度器
├── backtest/                            # 回测引擎
├── tests/                               # 测试用例
├── main.py                              # CLI 入口
└── pyproject.toml
```

## 环境变量

详见 `.env.example`，主要包括：

- **LLM**: `LLM_PROVIDER`, `QUICK_MODEL`, `DEEP_MODEL`, `OPENAI_API_KEY`
- **数据源（扩展可选）**: `TUSHARE_TOKEN`, `LONGBRIDGE_APP_KEY`
- **搜索**: `TAVILY_API_KEY`
- **推送**: `WECOM_WEBHOOK_URL`, `FEISHU_APP_ID`, `TELEGRAM_BOT_TOKEN`...
- **数据库**: `DATABASE_URL` (默认 `sqlite:///finmind.db`)
- **调度**: `SCHEDULE_ENABLED`, `STOCK_LIST`

## 技术栈

- **Agent 编排**: LangGraph + LangChain
- **LLM 路由**: LiteLLM
- **A股数据（已实现）**: efinance, akshare
- **港美股数据（已实现）**: yfinance
- **扩展数据源（预留）**: tushare, baostock, pytdx, longbridge
- **持久化**: SQLAlchemy + Alembic
- **CLI**: typer + rich
- **调度**: schedule + exchange-calendars
- **记忆**: rank-bm25
- **日志**: loguru
