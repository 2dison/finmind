import pytest
import pandas as pd
from data.base import detect_market, REQUIRED_OHLCV_COLUMNS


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


def test_manager_fetch_stock_data_tries_next_source_after_failure():
    from data.base import BaseFetcher, DataFetcherManager

    class BrokenFetcher(BaseFetcher):
        def get_stock_data(self, ticker, start_date, end_date):
            raise RuntimeError("broken source")

        def get_indicators(self, ticker, indicators, date):
            return {}

        def get_fundamentals(self, ticker):
            return {}

        def get_balance_sheet(self, ticker):
            return {}

        def get_cashflow(self, ticker):
            return {}

        def get_income_statement(self, ticker):
            return {}

    class WorkingFetcher(BrokenFetcher):
        def get_stock_data(self, ticker, start_date, end_date):
            return pd.DataFrame([{"date": "2024-01-02", "close": 100.0}])

    manager = DataFetcherManager(vendor_config={"CN": ["broken", "working"]})
    manager.register("broken", BrokenFetcher)
    manager.register("working", WorkingFetcher)

    result = manager.fetch_stock_data("600519", "2024-01-01", "2024-01-03")
    assert result.source == "working"
    assert len(result.data) == 1
    assert result.audit["attempts"][0]["status"] == "failed"
    assert result.audit["attempts"][1]["status"] == "success"
