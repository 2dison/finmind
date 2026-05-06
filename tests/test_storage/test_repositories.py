import pytest
from datetime import date
from storage.database import get_engine, get_session
from storage.models import Base
from storage.repositories.analysis_repo import AnalysisRepository
from storage.repositories.backtest_repo import BacktestRepository
from storage.repositories.watchlist_repo import WatchlistRepository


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
    repo.add("600519", market="CN", tags=["鐧介厭"])
    repo.add("AAPL", market="US")
    items = repo.list_all()
    assert len(items) == 2
    cn_items = repo.list_by_market("CN")
    assert len(cn_items) == 1


def test_analysis_repository_saves_audit_fields(db_session):
    repo = AnalysisRepository(db_session)
    record = repo.save(
        ticker="600519",
        trade_date=date(2024, 1, 15),
        mode="parallel",
        signals_json=[],
        decision_json={"action": "HOLD"},
        report_md="# Test Report",
        run_id="analysis_20260506_101500_abcd1234",
        input_snapshot_json={"tickers": ["600519"]},
        model_config_json={"llm_provider": "openai"},
        data_sources_json={"price": [{"source": "efinance", "status": "success"}]},
    )
    assert record.run_id == "analysis_20260506_101500_abcd1234"
    assert record.input_snapshot_json["tickers"] == ["600519"]


def test_backtest_repository_saves_metrics_and_audit_fields(db_session):
    repo = BacktestRepository(db_session)
    record = repo.save(
        ticker="600519",
        strategy="fixed_days",
        period="2024-01-02 ~ 2024-01-05",
        metrics_json={
            "total_return": 0.1,
            "max_drawdown": 0.02,
            "sharpe_ratio": 1.2,
            "win_rate": 0.5,
            "trade_count": 1,
        },
        run_id="backtest_20260506_101500_abcd1234",
        input_snapshot_json={"ticker": "600519"},
        model_config_json={"openai_api_key": "***REDACTED***"},
        data_sources_json={},
    )

    assert record.run_id == "backtest_20260506_101500_abcd1234"
    assert record.total_return == 0.1
    assert record.max_drawdown == 0.02
    assert record.sharpe_ratio == 1.2
    assert record.win_rate == 0.5
    assert record.trade_count == 1
    assert record.input_snapshot_json["ticker"] == "600519"

