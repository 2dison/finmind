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
