# FinMind（金融智脑）— 系统设计文档

> **版本**：1.0  
> **日期**：2026-04-03  
> **状态**：待实现

---

## 1. 项目概述

### 1.1 定位

FinMind（金融智脑）是一个融合多智能体辩论、名投顾多视角分析、多源数据适配与全渠道推送的智能股票助手。以 A 股为核心，兼顾港美股，支持定时自动分析与深度研究两种工作模式。

### 1.2 核心能力来源

本项目融合三个开源项目的核心优势：

| 来源项目 | 借鉴能力 |
|---------|---------|
| **TradingAgents** | 多轮辩论式 Agent 协作、BM25 情景记忆、反思学习、Quick/Deep 双模型分离 |
| **ai-hedge-fund** | 拟人化名投顾 Agent（巴菲特/芒格/林奇等）、全栈 Web 架构 |
| **daily_stock_analysis** | A 股五大数据源、10+ 推送渠道、LiteLLM 统一接入、生产级调度、GitHub Actions 定时 |

### 1.3 免责声明

本项目仅供学习研究，不构成任何投资建议，不执行真实交易。

---

## 2. 需求规格

### 2.1 阶段规划

| 阶段 | 内容 | 优先级 |
|------|------|-------|
| **一期** | 定时自动分析推送 + 多 Agent 研究（并行 + 辩论）+ 回测 + CLI | 高 |
| **二期** | AI 对话问股 + Web 工作台（FastAPI + React）+ 组合管理 + Docker | 中 |

### 2.2 核心需求

| 需求 | 描述 |
|------|------|
| 双模式分析 | 名投顾并行模式（快速日常）+ 辩论式深度模式（精研），用户可切换 |
| 市场覆盖 | A 股为主（五大数据源），兼顾港股/美股 |
| 全渠道推送 | 企微、飞书、Telegram、Discord、邮件、钉钉、自定义 Webhook |
| 定时调度 | 本地 schedule + GitHub Actions 定时 workflow |
| LLM 混合接入 | Agent 编排走 LangChain（Quick/Deep），日常走 LiteLLM |
| 持久化 | SQLite 起步，SQLAlchemy 抽象，可切换 PostgreSQL |

---

## 3. 系统架构

### 3.1 分层融合架构

```
┌─────────────────────────────────────────────────────────┐
│                      入口层                              │
│  main.py(CLI)    scheduler(定时)    GitHub Actions(CI)   │
│  api/(FastAPI, 二期)                                    │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│               分析流水线（Pipeline）                      │
│  编排：数据获取 → Agent 分析 → 存储 → 推送               │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│              Agent 编排层（双模式引擎）                    │
│  ┌───────────────────┐  ┌─────────────────────────────┐ │
│  │ 名投顾并行模式      │  │  辩论式深度模式              │ │
│  │ (Quick 模型)       │  │  (Quick+Deep 模型)          │ │
│  │ 巴菲特/芒格/林奇... │  │  多空辩论→交易员→风控三方    │ │
│  └─────────┬─────────┘  └──────────────┬──────────────┘ │
│            └──────────┬────────────────┘                │
│                       ▼                                 │
│          统一 AgentState + 信号聚合                       │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│               LLM 客户端层（混合接入）                    │
│  LangChain 客户端（Agent 编排，Quick/Deep 分离）          │
│  LiteLLM 统一路由（日常推送，多Key/fallback/YAML路由）     │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│               数据层（多源适配）                           │
│  A股: efinance / akshare / tushare / baostock / pytdx   │
│  港美股: yfinance / longbridge                           │
│  新闻搜索: tavily / serpapi                               │
└────────────┬────────────────────────────┬───────────────┘
             │                            │
┌────────────▼──────────┐    ┌────────────▼──────────────┐
│      持久化层          │    │        推送层              │
│  SQLAlchemy + Alembic │    │  企微/飞书/TG/Discord/     │
│  SQLite / PostgreSQL  │    │  邮件/钉钉/Webhook         │
└───────────────────────┘    └───────────────────────────┘
```

### 3.2 设计原则

- **层间解耦**：每层通过明确接口通信，可独立测试和替换
- **数据源无感**：Agent 通过 `@tool` 函数调用数据，无需关心底层数据源差异
- **渐进式交付**：一期 CLI + 调度 + Agent + 数据 + 推送，二期加 API/Web，不影响已有模块
- **配置驱动**：所有行为通过环境变量 + 配置文件控制，适配 CI/本地/Docker 多种运行方式

---

## 4. 目录结构

```
finmind/
├── main.py                          # CLI 入口
├── pyproject.toml                   # 依赖管理（uv）
├── .env.example                     # 环境变量模板
├── .github/
│   └── workflows/
│       └── daily_analysis.yml       # GitHub Actions 定时分析
│
├── finmind/                         # 核心包
│   ├── __init__.py
│   ├── config.py                    # 全局配置
│   │
│   ├── agents/                      # Agent 编排层
│   │   ├── common/                  # 共享基础设施
│   │   │   ├── states.py            # AgentState、AnalystSignal
│   │   │   ├── memory.py            # BM25 情景记忆
│   │   │   └── signal_aggregator.py # 信号聚合
│   │   ├── parallel/               # 名投顾并行模式
│   │   │   ├── warren_buffett.py
│   │   │   ├── charlie_munger.py
│   │   │   ├── peter_lynch.py
│   │   │   ├── ben_graham.py
│   │   │   ├── cathie_wood.py
│   │   │   ├── fundamentals.py
│   │   │   ├── technicals.py
│   │   │   ├── sentiment.py
│   │   │   ├── risk_manager.py
│   │   │   ├── portfolio_manager.py
│   │   │   └── graph.py             # 并行模式 StateGraph 定义
│   │   ├── debate/                  # 辩论式深度模式
│   │   │   ├── analysts/            # 4 类分析师
│   │   │   │   ├── market_analyst.py
│   │   │   │   ├── news_analyst.py
│   │   │   │   ├── sentiment_analyst.py
│   │   │   │   └── fundamentals_analyst.py
│   │   │   ├── researchers/         # 多空研究员
│   │   │   │   ├── bull_researcher.py
│   │   │   │   └── bear_researcher.py
│   │   │   ├── managers/
│   │   │   │   ├── research_manager.py
│   │   │   │   └── portfolio_manager.py
│   │   │   ├── trader/
│   │   │   │   └── trader.py
│   │   │   ├── risk/                # 风控三方
│   │   │   │   ├── aggressive.py
│   │   │   │   ├── neutral.py
│   │   │   │   └── conservative.py
│   │   │   ├── graph.py             # 辩论模式 StateGraph 定义
│   │   │   └── reflection.py        # 反思与记忆更新
│   │   └── engine.py                # 统一分析引擎入口
│   │
│   ├── llm/                         # LLM 客户端层
│   │   ├── langchain_client.py      # LangChain 客户端（Quick/Deep）
│   │   ├── litellm_client.py        # LiteLLM 统一路由
│   │   └── model_catalog.py         # 模型目录
│   │
│   ├── data/                        # 数据层
│   │   ├── base.py                  # BaseFetcher + DataFetcherManager
│   │   ├── news.py                  # BaseNewsSearcher（tavily/serpapi）
│   │   ├── cache.py                 # 数据缓存管理
│   │   ├── fetchers/                # 各数据源实现
│   │   │   ├── efinance_fetcher.py
│   │   │   ├── akshare_fetcher.py
│   │   │   ├── tushare_fetcher.py
│   │   │   ├── baostock_fetcher.py
│   │   │   ├── pytdx_fetcher.py
│   │   │   ├── yfinance_fetcher.py
│   │   │   └── longbridge_fetcher.py
│   │   └── tools.py                 # Agent @tool 函数
│   │
│   ├── storage/                     # 持久化层
│   │   ├── database.py              # SQLAlchemy 引擎
│   │   ├── models.py                # ORM 模型
│   │   └── repositories/            # 数据访问层
│   │       ├── analysis_repo.py
│   │       ├── backtest_repo.py
│   │       └── watchlist_repo.py
│   │
│   ├── notification/                # 推送层
│   │   ├── base.py                  # BaseChannel 基类
│   │   ├── dispatcher.py            # 多渠道分发器
│   │   └── channels/                # 渠道实现
│   │       ├── wecom.py
│   │       ├── feishu.py
│   │       ├── telegram.py
│   │       ├── discord.py
│   │       ├── email.py
│   │       ├── dingtalk.py
│   │       └── webhook.py
│   │
│   ├── scheduler/                   # 调度层
│   │   └── scheduler.py             # 定时调度 + 交易日过滤
│   │
│   ├── pipeline/                    # 分析流水线
│   │   └── pipeline.py              # 编排全链路
│   │
│   └── backtest/                    # 回测模块
│       └── engine.py                # 回测引擎
│
├── api/                             # 二期：FastAPI Web 服务
│   └── (placeholder)
│
├── tests/                           # 测试
│   ├── test_agents/
│   ├── test_data/
│   ├── test_notification/
│   └── test_pipeline/
│
└── docs/                            # 文档
```

---

## 5. 模块详细设计

### 5.1 Agent 编排层

#### 5.1.1 统一数据结构（`agents/common/states.py`）

```python
@dataclass
class AnalystSignal:
    analyst_name: str
    direction: Literal["bullish", "bearish", "neutral"]
    confidence: float       # 0.0 - 1.0
    reasoning: str
    metrics: dict[str, float | str]

class FinalDecision(TypedDict):
    action: Literal["BUY", "HOLD", "SELL"]
    confidence: float
    reasoning: str
    position_size: float

class DebateEntry(TypedDict):
    round: int
    speaker: str
    stance: Literal["bullish", "bearish", "neutral"]
    argument: str

class AnalysisResult:
    ticker: str
    trade_date: str
    market: str
    mode: str               # "parallel" / "debate"
    analyst_signals: list[AnalystSignal]
    final_decision: FinalDecision
    report_markdown: str
    elapsed_seconds: float

class MarketReview:
    date: str
    market: str             # "CN" / "HK" / "US"
    summary: str
    strategy_suggestion: str
    report_markdown: str

class BacktestResult:
    ticker: str
    period: str             # "2024-01-01 ~ 2024-12-31"
    total_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    trade_count: int
    details_json: dict

class AgentState(TypedDict):
    ticker: str
    trade_date: str
    market: str             # "CN" / "HK" / "US"

    # 数据报告
    market_report: str
    fundamentals_report: str
    news_report: str
    sentiment_report: str

    # 分析师信号（两种模式统一输出）
    analyst_signals: list[AnalystSignal]

    # 辩论模式专用
    debate_history: list[DebateEntry]
    risk_debate_history: list[DebateEntry]

    # 最终决策
    final_decision: FinalDecision
```

#### 5.1.2 名投顾并行模式（`agents/parallel/`）

用 LangGraph `StateGraph` 编排，start_node 扇出到所有选中的名投顾 Agent 并行执行，汇聚到 risk_manager → portfolio_manager → END。

```
start_node
    ├── warren_buffett_agent  ─┐
    ├── charlie_munger_agent   │
    ├── peter_lynch_agent      ├── 并行
    ├── fundamentals_agent     │
    ├── technical_agent        │
    └── sentiment_agent       ─┘
                │
                ▼
        risk_manager
                │
                ▼
        portfolio_manager → END
```

每位名投顾 Agent 拥有独立 system prompt 编码其投资哲学：

| Agent | 投资哲学 |
|-------|---------|
| `warren_buffett` | 护城河、一致性盈利、定价权、内在价值 |
| `charlie_munger` | 多元思维模型、竞争优势、管理层诚信 |
| `peter_lynch` | 买你懂的、GARP/PEG 估值 |
| `ben_graham` | 安全边际、盈利稳定性、财务强度 |
| `cathie_wood` | 颠覆性创新、高采纳曲线、大 TAM |
| `fundamentals` | 结构化财务指标分析 |
| `technicals` | 趋势、动量、均值回归 |
| `sentiment` | 新闻情感 + 内部人交易信号 |

- 用户可通过 `selected_analysts` 参数选择启用哪些
- 使用 LangChain Quick 模型

#### 5.1.3 辩论式深度模式（`agents/debate/`）

用 LangGraph 构建带条件分支的辩论图：

```
4类分析师（技术/基本面/新闻/情绪）
        │ 四份报告
        ▼
Bull Researcher ←→ Bear Researcher
        │ 多轮辩论（max_debate_rounds 控制）
        ▼
Research Manager → investment_plan
        │
        ▼
     Trader → BUY/HOLD/SELL
        │
        ▼
Aggressive ←→ Neutral ←→ Conservative
        │ 风控三方辩论（max_risk_rounds 控制）
        ▼
Portfolio Manager → final_decision
```

- 条件边 `should_continue_debate()` 控制多空辩论轮次
- 条件边 `should_continue_risk()` 控制风控辩论轮次
- `FinancialSituationMemory`（BM25）提供历史相似情景检索
- `reflect_and_remember()` 基于收益反馈更新记忆库
- 分析师用 LangChain Quick 模型，深度推理节点用 LangChain Deep 模型

#### 5.1.4 信号聚合（`agents/common/signal_aggregator.py`）

```python
class SignalAggregator:
    def aggregate(
        self,
        signals: list[AnalystSignal],
        strategy: str = "confidence_weighted",
    ) -> FinalDecision:
        """
        聚合策略：
        - confidence_weighted：按各信号 confidence 加权投票
        - majority_vote：多数投票（bullish/bearish/neutral 计数）
        - conservative：仅当 >70% 信号同向时给出 BUY/SELL，否则 HOLD
        """
```

并行模式的 `portfolio_manager` 和辩论模式的 `portfolio_manager` 均通过 `SignalAggregator` 生成 `FinalDecision`，确保两种模式的输出逻辑一致。

#### 5.1.5 统一引擎入口（`agents/engine.py`）

```python
class AnalysisEngine:
    def analyze(
        self,
        ticker: str,
        trade_date: str,
        mode: str = "parallel",   # "parallel" | "debate"
        selected_analysts: list[str] | None = None,
        config_overrides: dict | None = None,
    ) -> AgentState:
        """统一分析入口，根据 mode 切换内部编排图"""

    def reflect(self, ticker: str, returns: dict) -> None:
        """仅 debate 模式：基于收益反馈更新 BM25 记忆"""
```

### 5.2 LLM 客户端层

#### 5.2.1 混合接入策略

| 场景 | 客户端 | 模型选择 |
|------|--------|---------|
| 辩论模式 — 分析师 | LangChain Quick | gpt-5.4-mini / claude-haiku-4-5 / gemini-3-flash |
| 辩论模式 — 深度推理 | LangChain Deep | gpt-5.4 / claude-opus-4-6 / gemini-3.1-pro |
| 名投顾并行 — 全部 | LangChain Quick | 统一快速模型 |
| 日常报告生成 | LiteLLM | 按 YAML 路由配置 |

#### 5.2.2 LangChain 客户端（`llm/langchain_client.py`）

```python
class LangChainClientFactory:
    def create_quick(self, provider: str) -> BaseChatModel
    def create_deep(self, provider: str) -> BaseChatModel
```

支持 provider 级别的思维增强参数：

- Google: `thinking_level`
- OpenAI: `reasoning_effort`
- Anthropic: `effort`

#### 5.2.3 LiteLLM 客户端（`llm/litellm_client.py`）

```python
class LiteLLMClient:
    def complete(self, messages, model=None) -> str
```

支持 YAML 路由配置、多 Key 轮询、fallback。

#### 5.2.4 模型目录（`llm/model_catalog.py`）

| Provider | Quick 模型 | Deep 模型 |
|----------|-----------|----------|
| OpenAI | gpt-5.4-mini / gpt-4.1 | gpt-5.4 / gpt-5.2 |
| Anthropic | claude-sonnet-4-6 / claude-haiku-4-5 | claude-opus-4-6 |
| Google | gemini-3-flash-preview / gemini-2.5-flash | gemini-3.1-pro-preview |
| xAI | grok-4-1-fast-non-reasoning | grok-4-0709 |
| DeepSeek | deepseek-chat | deepseek-reasoner |
| Ollama（本地）| qwen3:latest | — |

### 5.3 数据层

#### 5.3.1 数据源路由

```python
class DataFetcherManager:
    def get_fetcher(self, ticker: str, market: str = "auto") -> BaseFetcher:
        """
        market: 'CN'/'HK'/'US'/'auto'
        auto 模式识别规则：
        - 纯数字 6 位且以 6/0/3 开头 → CN（如 600519, 000858, 300001）
        - 纯数字 5 位 → HK（如 00700, 09988）
        - 含字母 → US（如 AAPL, TSLA）
        - 无法识别 → 抛出 ValueError，要求显式传入 market
        """
```

按优先级链路由数据源，主源失败自动 fallback：

| 市场 | 优先级链 |
|------|---------|
| CN（A 股）| efinance → akshare → tushare → baostock → pytdx |
| HK（港股）| longbridge → yfinance → akshare |
| US（美股）| yfinance → longbridge |

#### 5.3.2 统一金融数据接口（`data/base.py`）

```python
REQUIRED_OHLCV_COLUMNS = ["date", "open", "high", "low", "close", "volume"]

class BaseFetcher(ABC):
    def get_stock_data(self, ticker, start_date, end_date) -> pd.DataFrame:
        """返回的 DataFrame 必须包含 REQUIRED_OHLCV_COLUMNS，date 列为 datetime 类型"""
    def get_indicators(self, ticker, indicators, date) -> dict
    def get_fundamentals(self, ticker) -> dict
    def get_balance_sheet(self, ticker) -> dict
    def get_cashflow(self, ticker) -> dict
    def get_income_statement(self, ticker) -> dict
```

#### 5.3.3 新闻搜索接口（`data/news.py`）

新闻搜索（tavily/serpapi）与金融数据 API 的调用模式不同，独立抽象：

```python
class BaseNewsSearcher(ABC):
    def search_stock_news(self, ticker: str, limit: int = 10) -> list[dict]
    def search_market_news(self, keywords: list[str], limit: int = 10) -> list[dict]
```

实现：`TavilySearcher`、`SerpAPISearcher`。按 `NEWS_SEARCH_PROVIDER` 环境变量切换。

#### 5.3.4 数据缓存策略

| 数据类型 | 缓存方式 | TTL |
|---------|---------|-----|
| 历史 K 线（已收盘日期）| 本地 parquet 文件 | 永不过期 |
| 当日实时行情 | 不缓存 | — |
| 基本面/财报 | 本地 parquet 文件 | 24 小时 |
| 新闻搜索结果 | 内存 | 1 小时 |

缓存目录：`data_cache_dir`（默认 `./cache`），按 `{market}/{ticker}/` 子目录组织。

#### 5.3.5 Agent 数据工具（`data/tools.py`）

封装为 LangChain `@tool` 装饰器函数，内部通过 `DataFetcherManager` 和 `BaseNewsSearcher` 路由。Agent 调用无需关心底层数据源。

### 5.4 推送层

#### 5.4.1 基类（`notification/base.py`）

```python
class BaseChannel(ABC):
    def send(self, title: str, content: str, content_type: str = "markdown") -> bool
    def is_configured(self) -> bool
```

#### 5.4.2 分发器（`notification/dispatcher.py`）

```python
class NotificationDispatcher:
    def dispatch(self, title: str, content: str):
        """遍历所有 is_configured()=True 的渠道并发推送"""
    def register_channel(self, name: str, channel: BaseChannel):
        """动态注册新渠道"""
```

#### 5.4.3 一期内置渠道

| 渠道 | 配置项 | 内容格式 |
|------|-------|---------|
| 企业微信 | `WECOM_WEBHOOK_URL` | Markdown |
| 飞书 | `FEISHU_APP_ID` / `FEISHU_APP_SECRET` | 富文本卡片 |
| Telegram | `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | Markdown |
| Discord | `DISCORD_WEBHOOK_URL` | Embed |
| 邮件 | `SMTP_*` 系列 | HTML |
| 钉钉 | `DINGTALK_WEBHOOK_URL` / `DINGTALK_SECRET` | Markdown |
| 自定义 Webhook | `CUSTOM_WEBHOOK_URL` | JSON |

新增渠道：实现 `BaseChannel`，在 `dispatcher.py` 中注册。

### 5.5 持久化层

#### 5.5.1 数据库（`storage/database.py`）

```python
def get_engine():
    db_url = os.getenv("DATABASE_URL", "sqlite:///finmind.db")
    return create_engine(db_url)
```

默认 SQLite 零配置，设置 `DATABASE_URL=postgresql://...` 切换。Alembic 管理 migration。

#### 5.5.2 ORM 模型（`storage/models.py`）

| 表 | 关键字段 | 用途 |
|---|---------|------|
| `analysis_records` | ticker, date, mode, signals_json, decision_json, report_md | 分析记录 |
| `market_reviews` | date, market, review_md | 大盘复盘 |
| `backtest_results` | ticker, strategy, period, metrics_json | 回测结果 |
| `watchlist` | ticker, market, added_at, tags | 自选股列表 |
| `memory_entries` | ticker, date, situation_text, outcome, embedding_key | BM25 情景记忆（debate 模式）|

### 5.6 流水线与调度

#### 5.6.1 分析流水线（`pipeline/pipeline.py`）

```python
class AnalysisPipeline:
    def run(self, tickers, mode="parallel", notify=True) -> list[AnalysisResult]:
        """
        1. 交易日过滤
        2. 遍历 tickers：数据获取 → Agent 分析 → 持久化
        3. 汇总报告 → 多渠道推送
        4. 可选：触发自动回测
        """

    def run_market_review(self) -> MarketReview:
        """大盘复盘"""
```

错误隔离：单只股票分析失败不影响其他标的。

#### 5.6.2 定时调度（`scheduler/scheduler.py`）

```python
class FinMindScheduler:
    def start(self, schedule_config):
        """
        - schedule 库定时触发
        - 触发前热加载 .env
        - 交易日历过滤（A/港/美不同日历）
        - 调用 AnalysisPipeline.run()
        """
```

可配置不同市场的调度时间（A 股 15:30，港股 16:30，美股 09:00）。

### 5.7 回测模块（`backtest/engine.py`）

```python
class BacktestEngine:
    def run(self, ticker, start_date, end_date, strategy="from_analysis") -> BacktestResult:
        """
        - from_analysis：从 analysis_records 读取历史决策模拟执行
        - 输出：收益率、最大回撤、夏普比率、胜率
        """
```

---

## 6. 全局配置

### 6.1 DEFAULT_CONFIG（`finmind/config.py`）

```python
DEFAULT_CONFIG = {
    # 基础
    "project_name": "FinMind",
    "results_dir": "./results",
    "data_cache_dir": "./cache",

    # LLM — LangChain（Agent 编排）
    "llm_provider": "openai",
    "quick_model": "gpt-5.4-mini",
    "deep_model": "gpt-5.4",
    "google_thinking_level": None,
    "openai_reasoning_effort": None,
    "anthropic_effort": None,

    # LLM — LiteLLM（日常推送）
    "litellm_model": "gpt-5.4-mini",
    "litellm_fallback_models": [],
    "litellm_api_keys": {},

    # Agent 模式
    "default_analysis_mode": "parallel",
    "max_debate_rounds": 1,
    "max_risk_rounds": 1,
    "selected_analysts": [],
    "output_language": "Chinese",

    # 数据源优先级
    "data_vendors": {
        "CN": ["efinance", "akshare", "tushare", "baostock", "pytdx"],
        "HK": ["longbridge", "yfinance", "akshare"],
        "US": ["yfinance", "longbridge"],
    },

    # 调度
    "schedule_enabled": False,
    "schedule_times": {           # 北京时间（CST, UTC+8）
        "CN": "15:30",             # A 股收盘后
        "HK": "16:30",             # 港股收盘后
        "US": "05:30",             # 美股收盘后（美东 16:30 = 北京 05:30）
    },

    # 推送
    "notification_channels": [
        "wecom", "feishu", "telegram", "discord",
        "email", "dingtalk", "webhook",
    ],

    # 数据库
    "database_url": "sqlite:///finmind.db",

    # 回测
    "backtest_enabled": False,
}
```

配置加载优先级：环境变量 > `.env` 文件 > `DEFAULT_CONFIG`。

一期不实现 `config_store` 表（运行时配置持久化），留到二期 Web 管理界面引入。

支持 `_reload_config()` 热加载（定时调度场景下每次触发前重新读取 `.env`）。

---

## 7. CLI 接口

```bash
# 单次分析（parallel 模式）
python main.py --tickers 600519,000858 --mode parallel

# 深度研究（debate 模式）
python main.py --tickers 600519 --mode debate

# 定时调度
python main.py --schedule

# 大盘复盘
python main.py --market-review

# 回测
python main.py --backtest --ticker 600519 --start 2024-01-01 --end 2024-12-31

# 指定 LLM
python main.py --tickers 600519 --llm-provider anthropic --quick-model claude-haiku-4-5

# 选择分析师
python main.py --tickers 600519 --mode parallel --analysts warren_buffett,peter_lynch

# 强制运行（跳过交易日检查）
python main.py --tickers 600519 --force-run
```

CLI 框架：typer + rich。

---

## 8. GitHub Actions 定时 Workflow

### 8.1 设计要点

| 要素 | 设计 |
|------|------|
| 定时触发 | `cron: '0 10 * * 1-5'`（UTC 10:00 = 北京时间 18:00，A 股盘后）|
| 手动触发 | `workflow_dispatch`，可选 mode / analysis_mode / force_run |
| 环境变量 | 所有 LLM Key / 数据源 Token / 推送凭据从 `secrets` 和 `vars` 注入 |
| 默认模式 | `parallel`（快速，token 消耗可控），debate 作为可选参数 |
| 并发控制 | `concurrency: { group: finmind-analysis, cancel-in-progress: false }` |
| 超时保护 | parallel 模式 30 分钟，debate 模式 60 分钟 |
| Artifact | 分析报告和日志上传保留 30 天 |
| 随机延迟 | 启动时随机延迟 0-60 秒，避免固定时间 API 访问 |

### 8.2 workflow_dispatch 输入参数

| 参数 | 类型 | 选项 | 说明 |
|------|------|------|------|
| `mode` | choice | full / market-only / stocks-only | 运行模式 |
| `analysis_mode` | choice | parallel / debate | Agent 分析模式 |
| `force_run` | boolean | true / false | 跳过交易日检查 |

### 8.3 与本地调度的关系

| 运行方式 | 适用场景 |
|---------|---------|
| GitHub Actions | 无需本地机器常驻，免费 CI 环境即可每日定时分析推送 |
| 本地 schedule | 需要持久化 SQLite 数据、使用辩论模式、或需要 Web 服务时 |
| 两者并存 | GitHub Actions 做日常 parallel 快速推送，本地做 debate 深度研究 |

---

## 9. 技术栈总表

| 层次 | 技术选型 | 来源 |
|------|---------|------|
| Agent 编排 | LangGraph ≥ 0.4 + LangChain | TradingAgents / ai-hedge-fund |
| Agent 记忆 | rank-bm25 | TradingAgents |
| LLM（编排）| langchain-openai / anthropic / google-genai | TradingAgents |
| LLM（日常）| LiteLLM | daily_stock_analysis |
| A 股数据 | efinance / akshare / tushare / baostock / pytdx | daily_stock_analysis |
| 港美股数据 | yfinance / longbridge | daily_stock_analysis |
| 新闻搜索 | tavily / serpapi | daily_stock_analysis |
| 推送 | lark-oapi / discord.py / dingtalk-stream | daily_stock_analysis |
| 持久化 | SQLAlchemy + Alembic | ai-hedge-fund |
| CLI | typer + rich | TradingAgents |
| 数据处理 | pandas ≥ 2.0 / numpy | 通用 |
| 定时调度 | schedule + exchange-calendars | daily_stock_analysis |
| 回测 | 自研引擎 | 新建 |
| 依赖管理 | uv（pyproject.toml）| TradingAgents |
| CI | GitHub Actions | daily_stock_analysis |
| 语言 | Python ≥ 3.10 | — |

### 二期新增

| 层次 | 技术选型 |
|------|---------|
| Web 后端 | FastAPI + uvicorn |
| Web 前端 | Vite + React + TypeScript + Tailwind CSS |
| 数据库迁移 | Alembic |
| 部署 | Docker + docker-compose |

---

## 10. 错误处理与限速策略

### 10.1 错误处理

| 场景 | 处理方式 |
|------|---------|
| 单只股票分析失败 | 捕获异常，记录日志，继续分析下一只，最终汇总失败信息告警推送 |
| 数据源请求失败 | 按优先级链自动 fallback 到下一个数据源 |
| 全数据源 fallback 失败 | 跳过该股票，记录到失败清单；部分数据缺失时 Agent 基于可用数据降级分析，报告中标注缺失项 |
| LLM 调用失败 | LiteLLM 侧走 fallback 模型列表；LangChain 侧按配置重试 |
| 推送渠道失败 | 单渠道失败不影响其他渠道，收集失败信息统一日志 |
| 数据库连接失败 | 日志告警，分析结果仍输出到 CLI 和推送 |
| GitHub Actions 超时 | timeout-minutes 保护，artifact 保存已完成的部分 |

### 10.2 限速与重试策略

使用 `tenacity` 库统一重试，各数据源独立 rate limiter：

| 数据源/服务 | 限速策略 | 重试策略 |
|------------|---------|---------|
| tushare | 每分钟 200 次（按积分级别调整）| 指数退避，最多重试 3 次 |
| akshare | 每秒 2 次（防反爬）| 固定间隔 1s，最多 3 次 |
| LLM API | 按 provider 的 RPM/TPM 限制 | 指数退避，429 响应时等待 Retry-After |
| 推送渠道 | 无主动限速 | 失败后重试 1 次，间隔 5s |

### 10.3 Pipeline 并发模型

Pipeline 遍历多只股票时使用 `concurrent.futures.ThreadPoolExecutor`：

- 默认 `max_workers=3`（通过 `MAX_WORKERS` 环境变量配置）
- 每个线程独立执行单只股票的完整分析链路
- LLM 调用是 I/O 密集型，线程池足以满足并发需求
- 推送层同样使用线程池并发推送所有渠道

---

## 11. 可观测性

### 11.1 日志框架

使用 `loguru` 作为日志框架：

| 日志级别 | 使用场景 |
|---------|---------|
| `DEBUG` | LLM 调用详情（prompt/response 摘要）、数据源请求详情 |
| `INFO` | 分析开始/完成、推送结果、调度触发 |
| `WARNING` | 数据源 fallback、数据缺失降级、推送渠道失败 |
| `ERROR` | 单只股票分析失败、全数据源失败、LLM 异常 |

### 11.2 Trace ID

每次 `AnalysisPipeline.run()` 调用生成唯一 `trace_id`，贯穿整个分析链路：

```
[trace_id=abc123] INFO  分析开始: 600519 mode=parallel
[trace_id=abc123] DEBUG 数据获取: efinance → 成功
[trace_id=abc123] DEBUG LLM 调用: warren_buffett → gpt-5.4-mini → 1.2s / 850 tokens
[trace_id=abc123] INFO  分析完成: 600519 → BUY (confidence=0.78)
```

### 11.3 关键指标（可选）

| 指标 | 说明 |
|------|------|
| `analysis_duration_seconds` | 单只股票分析总耗时 |
| `llm_tokens_used` | 每次分析的 LLM token 消耗 |
| `data_source_success_rate` | 各数据源的请求成功率 |
| `notification_success_rate` | 各推送渠道成功率 |

一期通过日志输出，二期可接入 Prometheus/Grafana。

---

## 12. 测试策略

### 12.1 测试框架

使用 `pytest` + `pytest-asyncio`。

### 12.2 测试分层

| 层次 | 覆盖范围 | Mock 策略 |
|------|---------|----------|
| **单元测试** | 信号聚合、市场识别、配置加载、数据格式验证 | 无外部依赖 |
| **Agent 测试** | 各 Agent 的 prompt 构建与信号输出格式 | 使用 LangChain `FakeLLM` 或录制-回放 |
| **数据层测试** | 各 fetcher 的返回格式验证 | Mock HTTP 请求（`responses` 库）|
| **集成测试** | Pipeline 端到端（数据→分析→存储→推送）| 全 Mock（LLM + 数据源 + 推送渠道）|

### 12.3 CI 中的测试

GitHub Actions CI workflow 运行 `pytest`（不含需要 API Key 的集成测试），通过环境变量 `CI=true` 区分。

---

## 13. 二期预留接口

为二期（Web + 对话）预留的扩展点，一期无需实现，但设计时避免阻塞：

| 模块 | 预留方式 |
|------|---------|
| `api/` 目录 | 一期创建 placeholder，二期实现 FastAPI 路由 |
| `AnalysisEngine.analyze()` | 返回完整 `AgentState`，API 层可直接序列化为 JSON 响应 |
| `storage/models.py` | 预留 `chat_sessions`、`portfolio_accounts` 等表（一期不建表）|
| `notification/dispatcher.py` | `register_channel()` 支持运行时动态注册，二期可通过 API 管理 |
| `config.py` | 配置结构支持嵌套扩展，二期加入 Web 相关配置无需重构 |
