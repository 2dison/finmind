# FinMind（金融智脑）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-agent intelligent stock assistant that supports both parallel celebrity-investor analysis and debate-style deep analysis, with multi-source data adapters, multi-channel push notifications, and scheduled automation.

**Architecture:** Layered fusion architecture — Entry Layer (CLI/Scheduler/CI) → Pipeline → Agent Engine (dual-mode) → LLM Clients (LangChain + LiteLLM) → Data Layer (multi-source) → Storage (SQLAlchemy) → Notification (multi-channel). Each layer communicates through well-defined interfaces and can be tested independently.

**Tech Stack:** Python ≥ 3.10, LangGraph, LangChain, LiteLLM, SQLAlchemy + Alembic, typer + rich, pandas, loguru, tenacity, schedule, exchange-calendars, pytest

**Spec:** `docs/superpowers/specs/2026-04-03-finmind-design.md`

## Progress Snapshot (2026-04-04)

- [x] 核心架构代码已落地：agents / llm / data / storage / notification / pipeline / scheduler / backtest / CLI
- [x] CI 已新增质量门禁：smoke + mojibake + ruff + 全量测试
- [x] Alembic 已补齐基线迁移：`alembic/versions/0001_initial_schema.py`
- [x] 测试命名空间与扁平化目录对齐（去除 `finmind.*` 旧 patch 路径）
- [x] 配置与文档已对齐当前已实现数据源（efinance / akshare / yfinance）
- [x] 新增最小端到端回归（pipeline -> sqlite 持久化）
- [ ] 待 CI 运行验证（当前本地 shell 环境不可用 python 命令）

---

## File Structure

```
finmind/
├── main.py                              # CLI 入口
├── pyproject.toml                       # 依赖管理
├── .env.example                         # 环境变量模板
├── .github/workflows/daily_analysis.yml # GitHub Actions 定时
├── alembic.ini                          # Alembic 配置
├── alembic/                             # 数据库迁移
│   ├── env.py
│   └── versions/
│
├── finmind/
│   ├── __init__.py
│   ├── config.py                        # 全局配置 + .env 加载
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── engine.py                    # AnalysisEngine 统一入口
│   │   ├── common/
│   │   │   ├── __init__.py
│   │   │   ├── states.py               # AgentState, AnalystSignal, FinalDecision 等
│   │   │   ├── memory.py               # FinancialSituationMemory (BM25)
│   │   │   └── signal_aggregator.py    # SignalAggregator
│   │   ├── parallel/
│   │   │   ├── __init__.py
│   │   │   ├── graph.py                # 并行模式 StateGraph
│   │   │   ├── warren_buffett.py
│   │   │   ├── charlie_munger.py
│   │   │   ├── peter_lynch.py
│   │   │   ├── cathie_wood.py
│   │   │   ├── fundamentals.py
│   │   │   ├── technicals.py
│   │   │   ├── sentiment.py
│   │   │   ├── risk_manager.py
│   │   │   └── portfolio_manager.py
│   │   └── debate/
│   │       ├── __init__.py
│   │       ├── graph.py                # 辩论模式 StateGraph
│   │       ├── reflection.py           # 反思与记忆更新
│   │       ├── analysts/
│   │       │   ├── __init__.py
│   │       │   ├── market_analyst.py
│   │       │   ├── news_analyst.py
│   │       │   ├── sentiment_analyst.py
│   │       │   └── fundamentals_analyst.py
│   │       ├── researchers/
│   │       │   ├── __init__.py
│   │       │   ├── bull_researcher.py
│   │       │   └── bear_researcher.py
│   │       ├── managers/
│   │       │   ├── __init__.py
│   │       │   ├── research_manager.py
│   │       │   └── portfolio_manager.py
│   │       ├── trader/
│   │       │   ├── __init__.py
│   │       │   └── trader.py
│   │       └── risk/
│   │           ├── __init__.py
│   │           ├── aggressive.py
│   │           ├── neutral.py
│   │           └── conservative.py
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── langchain_client.py         # LangChain Quick/Deep 工厂
│   │   ├── litellm_client.py           # LiteLLM 统一路由
│   │   └── model_catalog.py            # 模型目录
│   │
│   ├── data/
│   │   ├── __init__.py
│   │   ├── base.py                     # BaseFetcher + DataFetcherManager
│   │   ├── news.py                     # BaseNewsSearcher
│   │   ├── cache.py                    # 数据缓存
│   │   ├── tools.py                    # Agent @tool 函数
│   │   └── fetchers/
│   │       ├── __init__.py
│   │       ├── efinance_fetcher.py
│   │       ├── akshare_fetcher.py
│   │       ├── tushare_fetcher.py
│   │       ├── baostock_fetcher.py
│   │       ├── pytdx_fetcher.py
│   │       ├── yfinance_fetcher.py
│   │       └── longbridge_fetcher.py
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py                 # SQLAlchemy 引擎
│   │   ├── models.py                   # ORM 模型
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── analysis_repo.py
│   │       ├── backtest_repo.py
│   │       └── watchlist_repo.py
│   │
│   ├── notification/
│   │   ├── __init__.py
│   │   ├── base.py                     # BaseChannel
│   │   ├── dispatcher.py               # NotificationDispatcher
│   │   └── channels/
│   │       ├── __init__.py
│   │       ├── wecom.py
│   │       ├── feishu.py
│   │       ├── telegram.py
│   │       ├── discord.py
│   │       ├── email_channel.py
│   │       ├── dingtalk.py
│   │       └── webhook.py
│   │
│   ├── scheduler/
│   │   ├── __init__.py
│   │   └── scheduler.py                # FinMindScheduler
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── pipeline.py                 # AnalysisPipeline
│   │
│   └── backtest/
│       ├── __init__.py
│       └── engine.py                   # BacktestEngine
│
└── tests/
    ├── conftest.py                     # 共享 fixtures
    ├── test_config.py
    ├── test_agents/
    │   ├── test_states.py
    │   ├── test_signal_aggregator.py
    │   ├── test_memory.py
    │   ├── test_parallel_graph.py
    │   ├── test_debate_graph.py
    │   └── test_engine.py
    ├── test_data/
    │   ├── test_base.py
    │   ├── test_cache.py
    │   ├── test_news.py
    │   └── test_fetchers/
    ├── test_llm/
    │   ├── test_langchain_client.py
    │   └── test_litellm_client.py
    ├── test_storage/
    │   ├── test_database.py
    │   └── test_repositories.py
    ├── test_notification/
    │   ├── test_dispatcher.py
    │   └── test_channels/
    ├── test_pipeline/
    │   └── test_pipeline.py
    └── test_backtest/
        └── test_engine.py
```

---

## Task 1: 项目脚手架 + 配置模块

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `finmind/__init__.py`
- Create: `finmind/config.py`
- Create: `tests/conftest.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: 创建 pyproject.toml**

```toml
[project]
name = "finmind"
version = "0.1.0"
description = "FinMind - 融合多智能体的智能股票助手"
requires-python = ">=3.10"
dependencies = [
    # Agent 编排
    "langchain-core>=0.3.81",
    "langchain-openai>=0.3.23",
    "langchain-anthropic>=0.3.15",
    "langchain-google-genai>=2.1.5",
    "langgraph>=0.4.8",
    # LLM 统一路由
    "litellm>=1.40.0",
    # 数据处理
    "pandas>=2.3.0",
    "numpy>=1.26.0",
    # A 股数据源
    "efinance>=0.5.0",
    "akshare>=1.14.0",
    "baostock>=0.8.8",
    # 港美股数据源
    "yfinance>=0.2.63",
    # 搜索
    "tavily-python>=0.5.0",
    # 持久化
    "sqlalchemy>=2.0.0",
    "alembic>=1.13.0",
    # 推送
    "lark-oapi>=1.3.0",
    "discord.py>=2.3.0",
    "dingtalk-stream>=0.10.0",
    # CLI
    "typer>=0.21.0",
    "rich>=14.0.0",
    # 调度
    "schedule>=1.2.0",
    "exchange-calendars>=4.5.0",
    # 工具
    "python-dotenv>=1.0.0",
    "tenacity>=8.2.0",
    "loguru>=0.7.0",
    "rank-bm25>=0.2.2",
    "httpx>=0.27.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "responses>=0.25.0",
    "black>=24.0.0",
    "ruff>=0.4.0",
]
tushare = ["tushare>=1.4.0"]
pytdx = ["pytdx>=1.72"]
longbridge = ["longbridge>=2.0.0"]

[project.scripts]
finmind = "main:app"

[build-system]
requires = ["setuptools>=80.0.0"]
build-backend = "setuptools.build_meta"
```

- [ ] **Step 2: 创建 .env.example**

```env
# ========== LLM 配置 ==========
# LangChain 侧（Agent 编排）
LLM_PROVIDER=openai
QUICK_MODEL=gpt-5.4-mini
DEEP_MODEL=gpt-5.4
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_API_KEY=

# LiteLLM 侧（日常推送）
LITELLM_MODEL=gpt-5.4-mini
LITELLM_API_KEY=

# ========== 数据源 ==========
TUSHARE_TOKEN=
LONGBRIDGE_APP_KEY=
LONGBRIDGE_APP_SECRET=
LONGBRIDGE_ACCESS_TOKEN=

# ========== 搜索 ==========
TAVILY_API_KEY=
SERPAPI_API_KEY=

# ========== 推送渠道 ==========
WECOM_WEBHOOK_URL=
FEISHU_APP_ID=
FEISHU_APP_SECRET=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
DISCORD_WEBHOOK_URL=
SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASSWORD=
EMAIL_RECEIVERS=
DINGTALK_WEBHOOK_URL=
DINGTALK_SECRET=
CUSTOM_WEBHOOK_URL=

# ========== 数据库 ==========
DATABASE_URL=sqlite:///finmind.db

# ========== 调度 ==========
SCHEDULE_ENABLED=false
STOCK_LIST=600519

# ========== 系统 ==========
MAX_WORKERS=3
LOG_LEVEL=INFO
```

- [ ] **Step 3: 编写配置测试**

```python
# tests/test_config.py
import os
import pytest
from finmind.config import get_config, DEFAULT_CONFIG


def test_default_config_has_required_keys():
    required = [
        "llm_provider", "quick_model", "deep_model",
        "default_analysis_mode", "data_vendors", "database_url",
    ]
    for key in required:
        assert key in DEFAULT_CONFIG, f"Missing key: {key}"


def test_get_config_returns_defaults():
    config = get_config()
    assert config["llm_provider"] == "openai"
    assert config["default_analysis_mode"] == "parallel"


def test_env_overrides_default(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    config = get_config()
    assert config["llm_provider"] == "anthropic"


def test_data_vendors_cn_has_entries():
    config = get_config()
    assert len(config["data_vendors"]["CN"]) >= 3
```

- [ ] **Step 4: 运行测试验证失败**

Run: `pytest tests/test_config.py -v`
Expected: FAIL (module not found)

- [ ] **Step 5: 实现 config.py**

```python
# finmind/config.py
import os
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DEFAULT_CONFIG = {
    "project_name": "FinMind",
    "results_dir": "./results",
    "data_cache_dir": "./cache",
    "llm_provider": "openai",
    "quick_model": "gpt-5.4-mini",
    "deep_model": "gpt-5.4",
    "google_thinking_level": None,
    "openai_reasoning_effort": None,
    "anthropic_effort": None,
    "litellm_model": "gpt-5.4-mini",
    "litellm_fallback_models": [],
    "litellm_api_keys": {},
    "default_analysis_mode": "parallel",
    "max_debate_rounds": 1,
    "max_risk_rounds": 1,
    "selected_analysts": [],
    "output_language": "Chinese",
    "data_vendors": {
        "CN": ["efinance", "akshare", "tushare", "baostock", "pytdx"],
        "HK": ["longbridge", "yfinance", "akshare"],
        "US": ["yfinance", "longbridge"],
    },
    "schedule_enabled": False,
    "schedule_times": {
        "CN": "15:30",
        "HK": "16:30",
        "US": "05:30",
    },
    "notification_channels": [
        "wecom", "feishu", "telegram", "discord",
        "email", "dingtalk", "webhook",
    ],
    "database_url": "sqlite:///finmind.db",
    "backtest_enabled": False,
}

_ENV_TO_CONFIG = {
    "LLM_PROVIDER": ("llm_provider", str),
    "QUICK_MODEL": ("quick_model", str),
    "DEEP_MODEL": ("deep_model", str),
    "LITELLM_MODEL": ("litellm_model", str),
    "DEFAULT_ANALYSIS_MODE": ("default_analysis_mode", str),
    "DATABASE_URL": ("database_url", str),
    "SCHEDULE_ENABLED": ("schedule_enabled", lambda v: v.lower() in ("true", "1")),
    "LOG_LEVEL": ("log_level", str),
    "MAX_WORKERS": ("max_workers", int),
    "OUTPUT_LANGUAGE": ("output_language", str),
}


def get_config() -> dict:
    config = DEFAULT_CONFIG.copy()
    for env_key, (config_key, converter) in _ENV_TO_CONFIG.items():
        val = os.getenv(env_key)
        if val is not None:
            try:
                config[config_key] = converter(val)
            except (ValueError, TypeError):
                logger.warning(f"Invalid value for {env_key}: {val}")
    return config


def reload_config() -> dict:
    load_dotenv(override=True)
    return get_config()
```

- [ ] **Step 6: 创建 finmind/__init__.py 和 tests/conftest.py**

```python
# finmind/__init__.py
__version__ = "0.1.0"
```

```python
# tests/conftest.py
import os
import pytest

@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """确保测试间环境变量隔离"""
    for key in list(os.environ.keys()):
        if key.startswith(("LLM_", "QUICK_", "DEEP_", "LITELLM_", "DATABASE_")):
            monkeypatch.delenv(key, raising=False)
```

- [ ] **Step 7: 运行测试验证通过**

Run: `pytest tests/test_config.py -v`
Expected: 4 passed

- [ ] **Step 8: 提交**

```bash
git add pyproject.toml .env.example finmind/ tests/
git commit -m "feat: project scaffolding with config module"
```

---

## Task 2: 持久化层（数据库 + ORM 模型 + Repository）

**Files:**
- Create: `finmind/storage/__init__.py`
- Create: `finmind/storage/database.py`
- Create: `finmind/storage/models.py`
- Create: `finmind/storage/repositories/__init__.py`
- Create: `finmind/storage/repositories/analysis_repo.py`
- Create: `finmind/storage/repositories/backtest_repo.py`
- Create: `finmind/storage/repositories/watchlist_repo.py`
- Create: `alembic.ini`
- Create: `alembic/env.py`
- Create: `tests/test_storage/test_database.py`
- Create: `tests/test_storage/test_repositories.py`

- [ ] **Step 1: 编写数据库连接测试**

```python
# tests/test_storage/test_database.py
import pytest
from finmind.storage.database import get_engine, get_session


def test_get_engine_returns_engine():
    engine = get_engine("sqlite:///:memory:")
    assert engine is not None


def test_get_session_returns_session():
    engine = get_engine("sqlite:///:memory:")
    with get_session(engine) as session:
        assert session is not None
```

- [ ] **Step 2: 运行测试验证失败**

Run: `pytest tests/test_storage/test_database.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 database.py**

```python
# finmind/storage/database.py
import os
from contextlib import contextmanager
from sqlalchemy import create_engine as sa_create_engine
from sqlalchemy.orm import sessionmaker, Session


def get_engine(db_url: str | None = None):
    url = db_url or os.getenv("DATABASE_URL", "sqlite:///finmind.db")
    return sa_create_engine(url, echo=False)


@contextmanager
def get_session(engine=None) -> Session:
    if engine is None:
        engine = get_engine()
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

- [ ] **Step 4: 运行测试验证通过**

Run: `pytest tests/test_storage/test_database.py -v`
Expected: 2 passed

- [ ] **Step 5: 编写 ORM 模型测试**

```python
# tests/test_storage/test_repositories.py
import pytest
from datetime import date
from finmind.storage.database import get_engine, get_session
from finmind.storage.models import Base, AnalysisRecord, Watchlist
from finmind.storage.repositories.analysis_repo import AnalysisRepository
from finmind.storage.repositories.watchlist_repo import WatchlistRepository


@pytest.fixture
def db_session():
    engine = get_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        yield session


def test_save_and_load_analysis(db_session):
    repo = AnalysisRepository(db_session)
    repo.save(
        ticker="600519",
        trade_date=date(2024, 1, 15),
        mode="parallel",
        signals_json=[{"analyst_name": "warren_buffett", "direction": "bullish"}],
        decision_json={"action": "BUY", "confidence": 0.8},
        report_md="# Test Report",
    )
    records = repo.find_by_ticker("600519")
    assert len(records) == 1
    assert records[0].mode == "parallel"


def test_watchlist_add_and_list(db_session):
    repo = WatchlistRepository(db_session)
    repo.add("600519", market="CN", tags=["白酒"])
    repo.add("AAPL", market="US")
    items = repo.list_all()
    assert len(items) == 2
    cn_items = repo.list_by_market("CN")
    assert len(cn_items) == 1
```

- [ ] **Step 6: 实现 ORM 模型 (models.py)**

```python
# finmind/storage/models.py
from datetime import date, datetime
from sqlalchemy import Column, String, Date, DateTime, Text, Float, Integer, JSON
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    trade_date = Column(Date, nullable=False, index=True)
    mode = Column(String(20), nullable=False)
    signals_json = Column(JSON)
    decision_json = Column(JSON)
    report_md = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class MarketReview(Base):
    __tablename__ = "market_reviews"
    id = Column(Integer, primary_key=True, autoincrement=True)
    review_date = Column(Date, nullable=False, index=True)
    market = Column(String(10), nullable=False)
    review_md = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class BacktestResult(Base):
    __tablename__ = "backtest_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    strategy = Column(String(50), nullable=False)
    period = Column(String(50))
    metrics_json = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


class Watchlist(Base):
    __tablename__ = "watchlist"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, unique=True)
    market = Column(String(10), nullable=False)
    tags = Column(JSON, default=list)
    added_at = Column(DateTime, default=datetime.utcnow)


class MemoryEntry(Base):
    __tablename__ = "memory_entries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    trade_date = Column(Date, nullable=False)
    situation_text = Column(Text, nullable=False)
    outcome = Column(Text)
    embedding_key = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 7: 实现 Repository 类**

```python
# finmind/storage/repositories/analysis_repo.py
from datetime import date
from sqlalchemy.orm import Session
from finmind.storage.models import AnalysisRecord


class AnalysisRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(self, ticker: str, trade_date: date, mode: str,
             signals_json: list, decision_json: dict, report_md: str) -> AnalysisRecord:
        record = AnalysisRecord(
            ticker=ticker, trade_date=trade_date, mode=mode,
            signals_json=signals_json, decision_json=decision_json,
            report_md=report_md,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def find_by_ticker(self, ticker: str) -> list[AnalysisRecord]:
        return self._session.query(AnalysisRecord).filter_by(ticker=ticker).all()

    def find_by_date(self, trade_date: date) -> list[AnalysisRecord]:
        return self._session.query(AnalysisRecord).filter_by(trade_date=trade_date).all()
```

```python
# finmind/storage/repositories/watchlist_repo.py
from sqlalchemy.orm import Session
from finmind.storage.models import Watchlist


class WatchlistRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, ticker: str, market: str, tags: list[str] | None = None) -> Watchlist:
        item = Watchlist(ticker=ticker, market=market, tags=tags or [])
        self._session.add(item)
        self._session.flush()
        return item

    def list_all(self) -> list[Watchlist]:
        return self._session.query(Watchlist).all()

    def list_by_market(self, market: str) -> list[Watchlist]:
        return self._session.query(Watchlist).filter_by(market=market).all()

    def remove(self, ticker: str) -> None:
        self._session.query(Watchlist).filter_by(ticker=ticker).delete()
```

```python
# finmind/storage/repositories/backtest_repo.py
from sqlalchemy.orm import Session
from finmind.storage.models import BacktestResult


class BacktestRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(self, ticker: str, strategy: str, period: str,
             metrics_json: dict) -> BacktestResult:
        record = BacktestResult(
            ticker=ticker, strategy=strategy, period=period,
            metrics_json=metrics_json,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def find_by_ticker(self, ticker: str) -> list[BacktestResult]:
        return self._session.query(BacktestResult).filter_by(ticker=ticker).all()
```

- [ ] **Step 8: 运行测试验证通过**

Run: `pytest tests/test_storage/ -v`
Expected: 4 passed

- [ ] **Step 9: 初始化 Alembic**

Run: `alembic init alembic`

修改 `alembic/env.py` 中的 `target_metadata = Base.metadata`，`alembic.ini` 中的 `sqlalchemy.url`。

- [ ] **Step 10: 提交**

```bash
git add finmind/storage/ tests/test_storage/ alembic/ alembic.ini
git commit -m "feat: storage layer with SQLAlchemy models and repositories"
```

---

## Task 3: Agent 公共数据结构 + 信号聚合

**Files:**
- Create: `finmind/agents/__init__.py`
- Create: `finmind/agents/common/__init__.py`
- Create: `finmind/agents/common/states.py`
- Create: `finmind/agents/common/signal_aggregator.py`
- Create: `tests/test_agents/test_states.py`
- Create: `tests/test_agents/test_signal_aggregator.py`

- [ ] **Step 1: 编写数据结构测试**

```python
# tests/test_agents/test_states.py
from finmind.agents.common.states import AnalystSignal, FinalDecision, DebateEntry


def test_analyst_signal_creation():
    signal = AnalystSignal(
        analyst_name="warren_buffett",
        direction="bullish",
        confidence=0.85,
        reasoning="Strong moat and consistent earnings",
        metrics={"roe": 0.25, "pe_ratio": 30.5},
    )
    assert signal.direction == "bullish"
    assert 0 <= signal.confidence <= 1


def test_final_decision_fields():
    decision = FinalDecision(
        action="BUY", confidence=0.8,
        reasoning="Consensus bullish", position_size=0.1,
    )
    assert decision["action"] == "BUY"


def test_debate_entry_fields():
    entry = DebateEntry(round=1, speaker="bull", stance="bullish", argument="Revenue growth 20%")
    assert entry["round"] == 1
```

- [ ] **Step 2: 运行测试验证失败**

Run: `pytest tests/test_agents/test_states.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 states.py**

```python
# finmind/agents/common/states.py
from dataclasses import dataclass, field
from typing import Literal, TypedDict


@dataclass
class AnalystSignal:
    analyst_name: str
    direction: Literal["bullish", "bearish", "neutral"]
    confidence: float
    reasoning: str
    metrics: dict[str, float | str] = field(default_factory=dict)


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


class AgentState(TypedDict, total=False):
    ticker: str
    trade_date: str
    market: str
    market_report: str
    fundamentals_report: str
    news_report: str
    sentiment_report: str
    analyst_signals: list[AnalystSignal]
    debate_history: list[DebateEntry]
    risk_debate_history: list[DebateEntry]
    final_decision: FinalDecision


@dataclass
class AnalysisResult:
    ticker: str
    trade_date: str
    market: str
    mode: str
    analyst_signals: list[AnalystSignal]
    final_decision: FinalDecision
    report_markdown: str
    elapsed_seconds: float = 0.0


@dataclass
class MarketReviewResult:
    date: str
    market: str
    summary: str
    strategy_suggestion: str
    report_markdown: str


@dataclass
class BacktestMetrics:
    ticker: str
    period: str
    total_return: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float
    trade_count: int
    details: dict = field(default_factory=dict)
```

- [ ] **Step 4: 运行测试验证通过**

Run: `pytest tests/test_agents/test_states.py -v`
Expected: 3 passed

- [ ] **Step 5: 编写信号聚合测试**

```python
# tests/test_agents/test_signal_aggregator.py
from finmind.agents.common.states import AnalystSignal
from finmind.agents.common.signal_aggregator import SignalAggregator


def _make_signal(name, direction, confidence):
    return AnalystSignal(
        analyst_name=name, direction=direction,
        confidence=confidence, reasoning="test", metrics={},
    )


def test_confidence_weighted_bullish():
    signals = [
        _make_signal("a", "bullish", 0.9),
        _make_signal("b", "bullish", 0.7),
        _make_signal("c", "bearish", 0.3),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="confidence_weighted")
    assert decision["action"] == "BUY"
    assert decision["confidence"] > 0.5


def test_majority_vote_hold():
    signals = [
        _make_signal("a", "bullish", 0.6),
        _make_signal("b", "neutral", 0.5),
        _make_signal("c", "bearish", 0.5),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="majority_vote")
    assert decision["action"] == "HOLD"


def test_conservative_requires_strong_consensus():
    signals = [
        _make_signal("a", "bullish", 0.9),
        _make_signal("b", "bullish", 0.8),
        _make_signal("c", "neutral", 0.4),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="conservative")
    assert decision["action"] in ("BUY", "HOLD")


def test_empty_signals_returns_hold():
    agg = SignalAggregator()
    decision = agg.aggregate([], strategy="confidence_weighted")
    assert decision["action"] == "HOLD"
```

- [ ] **Step 6: 实现 signal_aggregator.py**

```python
# finmind/agents/common/signal_aggregator.py
from finmind.agents.common.states import AnalystSignal, FinalDecision

DIRECTION_SCORE = {"bullish": 1.0, "neutral": 0.0, "bearish": -1.0}


class SignalAggregator:
    def aggregate(
        self,
        signals: list[AnalystSignal],
        strategy: str = "confidence_weighted",
    ) -> FinalDecision:
        if not signals:
            return FinalDecision(action="HOLD", confidence=0.0, reasoning="No signals", position_size=0.0)

        method = {
            "confidence_weighted": self._confidence_weighted,
            "majority_vote": self._majority_vote,
            "conservative": self._conservative,
        }.get(strategy, self._confidence_weighted)

        return method(signals)

    def _confidence_weighted(self, signals: list[AnalystSignal]) -> FinalDecision:
        total_weight = sum(s.confidence for s in signals)
        if total_weight == 0:
            return FinalDecision(action="HOLD", confidence=0.0, reasoning="Zero total confidence", position_size=0.0)

        weighted_score = sum(DIRECTION_SCORE[s.direction] * s.confidence for s in signals) / total_weight
        action = "BUY" if weighted_score > 0.2 else ("SELL" if weighted_score < -0.2 else "HOLD")
        confidence = abs(weighted_score)
        reasons = [f"{s.analyst_name}: {s.direction} ({s.confidence:.0%})" for s in signals]

        return FinalDecision(
            action=action, confidence=round(confidence, 3),
            reasoning="; ".join(reasons), position_size=round(confidence * 0.1, 3),
        )

    def _majority_vote(self, signals: list[AnalystSignal]) -> FinalDecision:
        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        for s in signals:
            counts[s.direction] += 1
        dominant = max(counts, key=counts.get)
        total = len(signals)
        ratio = counts[dominant] / total

        if dominant == "bullish" and ratio > 0.5:
            action = "BUY"
        elif dominant == "bearish" and ratio > 0.5:
            action = "SELL"
        else:
            action = "HOLD"

        return FinalDecision(
            action=action, confidence=round(ratio, 3),
            reasoning=f"Majority {dominant} ({counts[dominant]}/{total})",
            position_size=round(ratio * 0.1, 3),
        )

    def _conservative(self, signals: list[AnalystSignal]) -> FinalDecision:
        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        for s in signals:
            counts[s.direction] += 1
        total = len(signals)

        for direction in ("bullish", "bearish"):
            if counts[direction] / total >= 0.7:
                action = "BUY" if direction == "bullish" else "SELL"
                return FinalDecision(
                    action=action, confidence=round(counts[direction] / total, 3),
                    reasoning=f"Strong consensus {direction} ({counts[direction]}/{total})",
                    position_size=0.05,
                )

        return FinalDecision(action="HOLD", confidence=0.3, reasoning="No strong consensus", position_size=0.0)
```

- [ ] **Step 7: 运行测试验证通过**

Run: `pytest tests/test_agents/test_signal_aggregator.py -v`
Expected: 4 passed

- [ ] **Step 8: 提交**

```bash
git add finmind/agents/ tests/test_agents/
git commit -m "feat: agent common states and signal aggregator"
```

---

## Task 4: 数据层基础（BaseFetcher + DataFetcherManager + 缓存）

**Files:**
- Create: `finmind/data/__init__.py`
- Create: `finmind/data/base.py`
- Create: `finmind/data/cache.py`
- Create: `finmind/data/news.py`
- Create: `finmind/data/fetchers/__init__.py`
- Create: `tests/test_data/test_base.py`
- Create: `tests/test_data/test_cache.py`
- Create: `tests/test_data/test_news.py`

- [ ] **Step 1: 编写市场识别和 fetcher 路由测试**

```python
# tests/test_data/test_base.py
import pytest
from finmind.data.base import DataFetcherManager, detect_market, REQUIRED_OHLCV_COLUMNS


def test_detect_market_cn():
    assert detect_market("600519") == "CN"
    assert detect_market("000858") == "CN"
    assert detect_market("300001") == "CN"


def test_detect_market_hk():
    assert detect_market("00700") == "HK"
    assert detect_market("09988") == "HK"


def test_detect_market_us():
    assert detect_market("AAPL") == "US"
    assert detect_market("TSLA") == "US"


def test_detect_market_ambiguous_raises():
    with pytest.raises(ValueError):
        detect_market("12345678")


def test_required_columns():
    assert "date" in REQUIRED_OHLCV_COLUMNS
    assert "close" in REQUIRED_OHLCV_COLUMNS
    assert len(REQUIRED_OHLCV_COLUMNS) == 6
```

- [ ] **Step 2: 运行测试验证失败**

Run: `pytest tests/test_data/test_base.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 base.py**

```python
# finmind/data/base.py
import re
from abc import ABC, abstractmethod
import pandas as pd
from loguru import logger

REQUIRED_OHLCV_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def detect_market(ticker: str, market: str = "auto") -> str:
    if market != "auto":
        return market.upper()
    if re.match(r'^[A-Za-z]+$', ticker):
        return "US"
    if re.match(r'^[036]\d{5}$', ticker):
        return "CN"
    if re.match(r'^\d{5}$', ticker):
        return "HK"
    raise ValueError(
        f"Cannot auto-detect market for ticker '{ticker}'. "
        f"Pass market='CN'/'HK'/'US' explicitly."
    )


class BaseFetcher(ABC):
    @abstractmethod
    def get_stock_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        ...

    @abstractmethod
    def get_indicators(self, ticker: str, indicators: list[str], date: str) -> dict:
        ...

    @abstractmethod
    def get_fundamentals(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_balance_sheet(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_cashflow(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_income_statement(self, ticker: str) -> dict:
        ...


class DataFetcherManager:
    def __init__(self, vendor_config: dict[str, list[str]] | None = None):
        self._vendor_config = vendor_config or {
            "CN": ["efinance", "akshare"],
            "HK": ["yfinance"],
            "US": ["yfinance"],
        }
        self._fetcher_registry: dict[str, type[BaseFetcher]] = {}

    def register(self, name: str, fetcher_cls: type[BaseFetcher]):
        self._fetcher_registry[name] = fetcher_cls

    def get_fetcher(self, ticker: str, market: str = "auto") -> BaseFetcher:
        detected = detect_market(ticker, market)
        vendors = self._vendor_config.get(detected, [])
        for vendor in vendors:
            cls = self._fetcher_registry.get(vendor)
            if cls is not None:
                logger.debug(f"Using {vendor} fetcher for {ticker} ({detected})")
                return cls()
        raise RuntimeError(
            f"No available fetcher for {ticker} (market={detected}). "
            f"Configured vendors: {vendors}"
        )
```

- [ ] **Step 4: 运行测试验证通过**

Run: `pytest tests/test_data/test_base.py -v`
Expected: 5 passed

- [ ] **Step 5: 编写缓存测试并实现**

```python
# tests/test_data/test_cache.py
import tempfile
import pandas as pd
from finmind.data.cache import DataCache


def test_cache_write_and_read(tmp_path):
    cache = DataCache(cache_dir=str(tmp_path))
    df = pd.DataFrame({"date": ["2024-01-01"], "close": [100.0]})
    cache.save_ohlcv("600519", "CN", df)
    loaded = cache.load_ohlcv("600519", "CN")
    assert loaded is not None
    assert len(loaded) == 1


def test_cache_miss_returns_none(tmp_path):
    cache = DataCache(cache_dir=str(tmp_path))
    assert cache.load_ohlcv("AAPL", "US") is None
```

```python
# finmind/data/cache.py
from pathlib import Path
import pandas as pd
from loguru import logger


class DataCache:
    def __init__(self, cache_dir: str = "./cache"):
        self._cache_dir = Path(cache_dir)

    def _ohlcv_path(self, ticker: str, market: str) -> Path:
        return self._cache_dir / market / ticker / "ohlcv.parquet"

    def save_ohlcv(self, ticker: str, market: str, df: pd.DataFrame) -> None:
        path = self._ohlcv_path(ticker, market)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path, index=False)
        logger.debug(f"Cached OHLCV for {ticker} ({market})")

    def load_ohlcv(self, ticker: str, market: str) -> pd.DataFrame | None:
        path = self._ohlcv_path(ticker, market)
        if not path.exists():
            return None
        return pd.read_parquet(path)
```

- [ ] **Step 6: 编写新闻搜索接口并实现**

```python
# tests/test_data/test_news.py
from finmind.data.news import BaseNewsSearcher


def test_base_news_searcher_is_abstract():
    import pytest
    with pytest.raises(TypeError):
        BaseNewsSearcher()
```

```python
# finmind/data/news.py
from abc import ABC, abstractmethod


class BaseNewsSearcher(ABC):
    @abstractmethod
    def search_stock_news(self, ticker: str, limit: int = 10) -> list[dict]:
        ...

    @abstractmethod
    def search_market_news(self, keywords: list[str], limit: int = 10) -> list[dict]:
        ...
```

- [ ] **Step 7: 运行全部数据层测试**

Run: `pytest tests/test_data/ -v`
Expected: 8 passed

- [ ] **Step 8: 提交**

```bash
git add finmind/data/ tests/test_data/
git commit -m "feat: data layer with BaseFetcher, DataFetcherManager, cache and news interfaces"
```

---

## Task 5: 数据源 Fetcher 实现（efinance + akshare + yfinance）

**Files:**
- Create: `finmind/data/fetchers/efinance_fetcher.py`
- Create: `finmind/data/fetchers/akshare_fetcher.py`
- Create: `finmind/data/fetchers/yfinance_fetcher.py`
- Create: `tests/test_data/test_fetchers/test_efinance.py`

一期先实现 3 个核心 fetcher（efinance / akshare / yfinance），其余 4 个（tushare / baostock / pytdx / longbridge）结构相同，按需补充。

- [ ] **Step 1: 实现 efinance_fetcher 并编写集成测试**

实现 `EfinanceFetcher(BaseFetcher)`，`get_stock_data()` 调用 `efinance.stock.get_quote_history()`，返回标准 REQUIRED_OHLCV_COLUMNS 的 DataFrame。

- [ ] **Step 2: 实现 akshare_fetcher**

实现 `AkshareFetcher(BaseFetcher)`，`get_stock_data()` 调用 `akshare.stock_zh_a_hist()`。

- [ ] **Step 3: 实现 yfinance_fetcher**

实现 `YfinanceFetcher(BaseFetcher)`，`get_stock_data()` 调用 `yfinance.download()`。

- [ ] **Step 4: 运行 fetcher 测试（Mock HTTP 请求）**

Run: `pytest tests/test_data/test_fetchers/ -v`
Expected: All passed

- [ ] **Step 5: 提交**

```bash
git add finmind/data/fetchers/ tests/test_data/test_fetchers/
git commit -m "feat: implement efinance, akshare, yfinance fetchers"
```

---

## Task 6: LLM 客户端层

**Files:**
- Create: `finmind/llm/__init__.py`
- Create: `finmind/llm/langchain_client.py`
- Create: `finmind/llm/litellm_client.py`
- Create: `finmind/llm/model_catalog.py`
- Create: `tests/test_llm/test_langchain_client.py`
- Create: `tests/test_llm/test_litellm_client.py`

- [ ] **Step 1: 编写 LangChain 客户端测试**

```python
# tests/test_llm/test_langchain_client.py
from finmind.llm.langchain_client import LangChainClientFactory


def test_factory_creates_quick_model():
    factory = LangChainClientFactory(provider="openai", quick_model="gpt-5.4-mini", deep_model="gpt-5.4")
    llm = factory.create_quick()
    assert llm is not None
    assert llm.model_name == "gpt-5.4-mini"


def test_factory_creates_deep_model():
    factory = LangChainClientFactory(provider="openai", quick_model="gpt-5.4-mini", deep_model="gpt-5.4")
    llm = factory.create_deep()
    assert llm is not None
    assert llm.model_name == "gpt-5.4"
```

- [ ] **Step 2: 实现 langchain_client.py**

```python
# finmind/llm/langchain_client.py
from langchain_core.language_models import BaseChatModel


class LangChainClientFactory:
    def __init__(self, provider: str, quick_model: str, deep_model: str, **kwargs):
        self._provider = provider
        self._quick_model = quick_model
        self._deep_model = deep_model
        self._kwargs = kwargs

    def _create(self, model_name: str) -> BaseChatModel:
        if self._provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model_name, **self._kwargs)
        elif self._provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model_name, **self._kwargs)
        elif self._provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(model=model_name, **self._kwargs)
        raise ValueError(f"Unsupported provider: {self._provider}")

    def create_quick(self) -> BaseChatModel:
        return self._create(self._quick_model)

    def create_deep(self) -> BaseChatModel:
        return self._create(self._deep_model)
```

- [ ] **Step 3: 实现 litellm_client.py**

```python
# finmind/llm/litellm_client.py
import litellm
from loguru import logger


class LiteLLMClient:
    def __init__(self, model: str, fallback_models: list[str] | None = None):
        self._model = model
        self._fallbacks = fallback_models or []

    def complete(self, messages: list[dict], model: str | None = None) -> str:
        target = model or self._model
        models_to_try = [target] + self._fallbacks

        for m in models_to_try:
            try:
                response = litellm.completion(model=m, messages=messages)
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"LiteLLM call to {m} failed: {e}")
                continue

        raise RuntimeError(f"All LLM models failed: {models_to_try}")
```

- [ ] **Step 4: 实现 model_catalog.py**

```python
# finmind/llm/model_catalog.py
MODEL_CATALOG = {
    "openai": {
        "quick": ["gpt-5.4-mini", "gpt-5.4-nano", "gpt-4.1"],
        "deep": ["gpt-5.4", "gpt-5.2"],
    },
    "anthropic": {
        "quick": ["claude-sonnet-4-6", "claude-haiku-4-5"],
        "deep": ["claude-opus-4-6"],
    },
    "google": {
        "quick": ["gemini-3-flash-preview", "gemini-2.5-flash"],
        "deep": ["gemini-3.1-pro-preview", "gemini-2.5-pro"],
    },
    "xai": {
        "quick": ["grok-4-1-fast-non-reasoning"],
        "deep": ["grok-4-0709"],
    },
    "deepseek": {
        "quick": ["deepseek-chat"],
        "deep": ["deepseek-reasoner"],
    },
    "ollama": {
        "quick": ["qwen3:latest"],
        "deep": [],
    },
}


def get_available_models(provider: str) -> dict[str, list[str]]:
    return MODEL_CATALOG.get(provider, {"quick": [], "deep": []})
```

- [ ] **Step 5: 运行测试**

Run: `pytest tests/test_llm/ -v`
Expected: All passed (with appropriate mocking for LLM calls)

- [ ] **Step 6: 提交**

```bash
git add finmind/llm/ tests/test_llm/
git commit -m "feat: LLM client layer with LangChain factory and LiteLLM client"
```

---

## Task 7: 推送层（BaseChannel + Dispatcher + 7 个渠道）

**Files:**
- Create: `finmind/notification/__init__.py`
- Create: `finmind/notification/base.py`
- Create: `finmind/notification/dispatcher.py`
- Create: `finmind/notification/channels/*.py`（7 个文件）
- Create: `tests/test_notification/test_dispatcher.py`

- [ ] **Step 1: 编写 dispatcher 测试**

```python
# tests/test_notification/test_dispatcher.py
from finmind.notification.base import BaseChannel
from finmind.notification.dispatcher import NotificationDispatcher


class MockChannel(BaseChannel):
    def __init__(self, configured=True):
        self._configured = configured
        self.sent = []

    def is_configured(self) -> bool:
        return self._configured

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        self.sent.append((title, content))
        return True


def test_dispatch_sends_to_configured_channels():
    ch1 = MockChannel(configured=True)
    ch2 = MockChannel(configured=False)
    dispatcher = NotificationDispatcher()
    dispatcher.register_channel("ch1", ch1)
    dispatcher.register_channel("ch2", ch2)
    dispatcher.dispatch("Test Title", "Test Content")
    assert len(ch1.sent) == 1
    assert len(ch2.sent) == 0


def test_dispatch_with_no_channels_does_not_raise():
    dispatcher = NotificationDispatcher()
    dispatcher.dispatch("Title", "Content")
```

- [ ] **Step 2: 实现 base.py 和 dispatcher.py**

```python
# finmind/notification/base.py
from abc import ABC, abstractmethod


class BaseChannel(ABC):
    @abstractmethod
    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        ...

    @abstractmethod
    def is_configured(self) -> bool:
        ...
```

```python
# finmind/notification/dispatcher.py
from concurrent.futures import ThreadPoolExecutor
from loguru import logger
from finmind.notification.base import BaseChannel


class NotificationDispatcher:
    def __init__(self):
        self._channels: dict[str, BaseChannel] = {}

    def register_channel(self, name: str, channel: BaseChannel):
        self._channels[name] = channel

    def dispatch(self, title: str, content: str, content_type: str = "markdown"):
        active = {n: c for n, c in self._channels.items() if c.is_configured()}
        if not active:
            logger.info("No configured notification channels, skipping")
            return

        def _send(name: str, channel: BaseChannel):
            try:
                ok = channel.send(title, content, content_type)
                if ok:
                    logger.info(f"Notification sent via {name}")
                else:
                    logger.warning(f"Notification via {name} returned False")
            except Exception as e:
                logger.error(f"Notification via {name} failed: {e}")

        with ThreadPoolExecutor(max_workers=len(active)) as pool:
            for name, channel in active.items():
                pool.submit(_send, name, channel)
```

- [ ] **Step 3: 实现 7 个渠道（各 channel 文件结构统一）**

每个渠道实现 `BaseChannel`，`is_configured()` 检查对应环境变量，`send()` 调用对应 API。以 `wecom.py` 为例：

```python
# finmind/notification/channels/wecom.py
import os
import httpx
from finmind.notification.base import BaseChannel


class WecomChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("WECOM_WEBHOOK_URL"))

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        url = os.getenv("WECOM_WEBHOOK_URL")
        payload = {
            "msgtype": "markdown",
            "markdown": {"content": f"## {title}\n\n{content}"},
        }
        resp = httpx.post(url, json=payload, timeout=10)
        return resp.status_code == 200
```

其余 6 个渠道（feishu / telegram / discord / email / dingtalk / webhook）按相同模式实现。

- [ ] **Step 4: 运行测试**

Run: `pytest tests/test_notification/ -v`
Expected: All passed

- [ ] **Step 5: 提交**

```bash
git add finmind/notification/ tests/test_notification/
git commit -m "feat: notification layer with dispatcher and 7 channels"
```

---

## Task 8: Agent 数据工具（@tool 函数）

**Files:**
- Create: `finmind/data/tools.py`
- Create: `tests/test_data/test_tools.py`

- [ ] **Step 1: 实现 Agent 数据工具函数**

将 `DataFetcherManager` 和 `BaseNewsSearcher` 包装为 LangChain `@tool` 装饰器函数，供 Agent 节点调用。

```python
# finmind/data/tools.py
from langchain_core.tools import tool


@tool
def get_stock_data(ticker: str, start_date: str, end_date: str) -> str:
    """获取股票历史 K 线数据"""
    ...

@tool
def get_fundamentals(ticker: str) -> str:
    """获取股票基本面数据"""
    ...

@tool
def get_news(ticker: str, limit: int = 10) -> str:
    """搜索股票相关新闻"""
    ...

@tool
def get_indicators(ticker: str, indicators: str, date: str) -> str:
    """获取技术指标数据，indicators 用逗号分隔"""
    ...
```

- [ ] **Step 2: 运行测试**

Run: `pytest tests/test_data/test_tools.py -v`
Expected: All passed

- [ ] **Step 3: 提交**

```bash
git add finmind/data/tools.py tests/test_data/test_tools.py
git commit -m "feat: agent data tools with @tool decorators"
```

---

## Task 9: BM25 情景记忆

**Files:**
- Create: `finmind/agents/common/memory.py`
- Create: `tests/test_agents/test_memory.py`

- [ ] **Step 1: 编写记忆测试**

```python
# tests/test_agents/test_memory.py
from finmind.agents.common.memory import FinancialSituationMemory


def test_add_and_retrieve():
    mem = FinancialSituationMemory()
    mem.add_situation("NVDA showed strong earnings with 200% YoY growth", "BUY resulted in +15%")
    mem.add_situation("AAPL had weak guidance and declining margins", "SELL resulted in -5%")
    results = mem.get_memories("strong earnings growth semiconductor", top_k=1)
    assert len(results) == 1
    assert "NVDA" in results[0]["situation"]


def test_empty_memory_returns_empty():
    mem = FinancialSituationMemory()
    results = mem.get_memories("anything", top_k=5)
    assert len(results) == 0
```

- [ ] **Step 2: 实现 memory.py**

```python
# finmind/agents/common/memory.py
from rank_bm25 import BM25Okapi


class FinancialSituationMemory:
    def __init__(self):
        self._situations: list[dict] = []
        self._corpus: list[list[str]] = []
        self._bm25: BM25Okapi | None = None

    def add_situation(self, situation: str, outcome: str):
        self._situations.append({"situation": situation, "outcome": outcome})
        self._corpus.append(situation.lower().split())
        self._bm25 = BM25Okapi(self._corpus)

    def get_memories(self, query: str, top_k: int = 3) -> list[dict]:
        if not self._bm25 or not self._situations:
            return []
        tokenized_query = query.lower().split()
        scores = self._bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [self._situations[i] for i in top_indices if scores[i] > 0]
```

- [ ] **Step 3: 运行测试**

Run: `pytest tests/test_agents/test_memory.py -v`
Expected: 2 passed

- [ ] **Step 4: 提交**

```bash
git add finmind/agents/common/memory.py tests/test_agents/test_memory.py
git commit -m "feat: BM25 financial situation memory"
```

---

## Task 10: 名投顾并行模式（Agent 图）

**Files:**
- Create: `finmind/agents/parallel/graph.py`
- Create: `finmind/agents/parallel/warren_buffett.py`（代表实现）
- Create: `finmind/agents/parallel/fundamentals.py`
- Create: `finmind/agents/parallel/technicals.py`
- Create: `finmind/agents/parallel/sentiment.py`
- Create: `finmind/agents/parallel/risk_manager.py`
- Create: `finmind/agents/parallel/portfolio_manager.py`
- Create: `tests/test_agents/test_parallel_graph.py`

- [ ] **Step 1: 实现一个名投顾 Agent 作为模板（warren_buffett.py）**

每个名投顾 Agent 导出一个 `def agent_node(state: AgentState) -> dict` 函数，内部构建 prompt + 调用 LLM + 输出 AnalystSignal。

- [ ] **Step 2: 按模板实现其他名投顾和通用 Agent**

charlie_munger / peter_lynch / cathie_wood / fundamentals / technicals / sentiment / risk_manager / portfolio_manager，结构一致。

- [ ] **Step 3: 实现并行模式 StateGraph（graph.py）**

```python
# finmind/agents/parallel/graph.py
from langgraph.graph import StateGraph, START, END
from finmind.agents.common.states import AgentState


def build_parallel_graph(selected_analysts: list[str] | None = None) -> StateGraph:
    """构建名投顾并行模式的 LangGraph 图"""
    ...
```

- [ ] **Step 4: 编写图集成测试（使用 FakeLLM）**

```python
# tests/test_agents/test_parallel_graph.py
def test_parallel_graph_produces_final_decision():
    """使用 FakeLLM 跑完整图，验证输出包含 final_decision"""
    ...
```

- [ ] **Step 5: 运行测试**

Run: `pytest tests/test_agents/test_parallel_graph.py -v`
Expected: All passed

- [ ] **Step 6: 提交**

```bash
git add finmind/agents/parallel/ tests/test_agents/test_parallel_graph.py
git commit -m "feat: parallel mode with celebrity-investor agents and LangGraph"
```

---

## Task 11: 辩论式深度模式（Agent 图）

**Files:**
- Create: `finmind/agents/debate/graph.py`
- Create: `finmind/agents/debate/analysts/*.py`（4 个）
- Create: `finmind/agents/debate/researchers/*.py`（2 个）
- Create: `finmind/agents/debate/managers/*.py`（2 个）
- Create: `finmind/agents/debate/trader/trader.py`
- Create: `finmind/agents/debate/risk/*.py`（3 个）
- Create: `finmind/agents/debate/reflection.py`
- Create: `tests/test_agents/test_debate_graph.py`

- [ ] **Step 1: 实现辩论模式各 Agent 节点**

参照 TradingAgents 的角色分工，每个 Agent 实现 `def node(state: AgentState) -> dict` 函数。

- [ ] **Step 2: 实现辩论模式 StateGraph（graph.py）**

包含条件边 `should_continue_debate()` 和 `should_continue_risk()`。

- [ ] **Step 3: 实现 reflection.py**

`reflect_and_remember()` 基于收益反馈更新 BM25 记忆。

- [ ] **Step 4: 编写图集成测试（使用 FakeLLM）**

- [ ] **Step 5: 运行测试**

Run: `pytest tests/test_agents/test_debate_graph.py -v`
Expected: All passed

- [ ] **Step 6: 提交**

```bash
git add finmind/agents/debate/ tests/test_agents/test_debate_graph.py
git commit -m "feat: debate mode with bull/bear researchers, risk debate, and reflection"
```

---

## Task 12: 统一分析引擎

**Files:**
- Create: `finmind/agents/engine.py`
- Create: `tests/test_agents/test_engine.py`

- [ ] **Step 1: 编写引擎测试**

```python
# tests/test_agents/test_engine.py
def test_analyze_parallel_mode():
    engine = AnalysisEngine(config=test_config)
    result = engine.analyze("600519", "2024-01-15", mode="parallel")
    assert result.final_decision["action"] in ("BUY", "HOLD", "SELL")

def test_analyze_debate_mode():
    engine = AnalysisEngine(config=test_config)
    result = engine.analyze("600519", "2024-01-15", mode="debate")
    assert result.final_decision["action"] in ("BUY", "HOLD", "SELL")
```

- [ ] **Step 2: 实现 engine.py**

```python
# finmind/agents/engine.py
class AnalysisEngine:
    def analyze(self, ticker, trade_date, mode="parallel", selected_analysts=None, config_overrides=None) -> AnalysisResult:
        ...
    def reflect(self, ticker, returns) -> None:
        ...
```

- [ ] **Step 3: 运行测试**

Run: `pytest tests/test_agents/test_engine.py -v`
Expected: All passed

- [ ] **Step 4: 提交**

```bash
git add finmind/agents/engine.py tests/test_agents/test_engine.py
git commit -m "feat: unified AnalysisEngine with dual-mode support"
```

---

## Task 13: 分析流水线 + 调度器

**Files:**
- Create: `finmind/pipeline/__init__.py`
- Create: `finmind/pipeline/pipeline.py`
- Create: `finmind/scheduler/__init__.py`
- Create: `finmind/scheduler/scheduler.py`
- Create: `tests/test_pipeline/test_pipeline.py`

- [ ] **Step 1: 编写 Pipeline 测试**

```python
# tests/test_pipeline/test_pipeline.py
def test_pipeline_run_single_ticker():
    """全 Mock 环境下 pipeline.run() 返回 AnalysisResult 列表"""
    ...

def test_pipeline_error_isolation():
    """第一只股票失败不影响第二只"""
    ...
```

- [ ] **Step 2: 实现 pipeline.py**

```python
# finmind/pipeline/pipeline.py
class AnalysisPipeline:
    def run(self, tickers, mode="parallel", notify=True) -> list[AnalysisResult]:
        ...
    def run_market_review(self) -> MarketReviewResult:
        ...
```

- [ ] **Step 3: 实现 scheduler.py**

```python
# finmind/scheduler/scheduler.py
class FinMindScheduler:
    def start(self, schedule_config):
        ...
```

- [ ] **Step 4: 运行测试**

Run: `pytest tests/test_pipeline/ -v`
Expected: All passed

- [ ] **Step 5: 提交**

```bash
git add finmind/pipeline/ finmind/scheduler/ tests/test_pipeline/
git commit -m "feat: analysis pipeline and scheduler"
```

---

## Task 14: 回测引擎

**Files:**
- Create: `finmind/backtest/__init__.py`
- Create: `finmind/backtest/engine.py`
- Create: `tests/test_backtest/test_engine.py`

- [ ] **Step 1: 编写回测测试**

```python
# tests/test_backtest/test_engine.py
def test_backtest_from_analysis():
    """基于历史分析记录进行回测，验证返回 BacktestMetrics"""
    ...
```

- [ ] **Step 2: 实现 engine.py**

- [ ] **Step 3: 运行测试**

Run: `pytest tests/test_backtest/ -v`
Expected: All passed

- [ ] **Step 4: 提交**

```bash
git add finmind/backtest/ tests/test_backtest/
git commit -m "feat: backtest engine"
```

---

## Task 15: CLI 入口

**Files:**
- Create: `main.py`

- [ ] **Step 1: 实现 CLI（typer + rich）**

```python
# main.py
import typer
from rich.console import Console

app = typer.Typer(help="FinMind - 智能股票助手")
console = Console()

@app.command()
def analyze(tickers: str, mode: str = "parallel", ...):
    ...

@app.command()
def schedule():
    ...

@app.command()
def backtest(ticker: str, start: str, end: str):
    ...

@app.command()
def market_review():
    ...

if __name__ == "__main__":
    app()
```

- [ ] **Step 2: 手动测试 CLI help**

Run: `python main.py --help`
Expected: 显示 FinMind 帮助信息和所有子命令

- [ ] **Step 3: 提交**

```bash
git add main.py
git commit -m "feat: CLI entry point with typer"
```

---

## Task 16: GitHub Actions 定时 Workflow

**Files:**
- Create: `.github/workflows/daily_analysis.yml`

- [ ] **Step 1: 编写 workflow 文件**

参照 daily_stock_analysis 的 `daily_analysis.yml`，适配 FinMind 的 CLI 参数和环境变量。

包含：
- `schedule: cron: '0 10 * * 1-5'`
- `workflow_dispatch` 输入参数（mode / analysis_mode / force_run）
- 所有环境变量映射（LLM / 数据源 / 推送）
- 随机延迟、并发控制、超时保护、Artifact 上传

- [ ] **Step 2: 提交**

```bash
git add .github/workflows/daily_analysis.yml
git commit -m "ci: add GitHub Actions daily analysis workflow"
```

---

## Task 17: 集成验证 + 文档

- [ ] **Step 1: 运行全量测试**

Run: `pytest tests/ -v --tb=short`
Expected: All passed

- [ ] **Step 2: 更新 .env.example 确保与实际配置一致**

- [ ] **Step 3: 提交最终状态**

```bash
git add -A
git commit -m "chore: integration verification and final cleanup"
```
