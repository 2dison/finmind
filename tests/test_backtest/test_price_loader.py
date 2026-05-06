import sys
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

from backtest.price_loader import PriceLoader
from data.health import FetchResult, SourceAttempt


def test_load_from_csv_groups_prices_by_ticker(tmp_path: Path):
    path = tmp_path / "prices.csv"
    pd.DataFrame(
        [
            {
                "ticker": "600519",
                "date": "2024-01-02",
                "open": 99,
                "high": 101,
                "low": 98,
                "close": 100,
                "volume": 1000,
            },
            {
                "ticker": "600519",
                "date": "2024-01-03",
                "open": 100,
                "high": 106,
                "low": 99,
                "close": 105,
                "volume": 1100,
            },
        ]
    ).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    assert list(prices) == ["600519"]
    assert prices["600519"][0].date == "2024-01-02"
    assert prices["600519"][1].close == 105.0


def test_load_from_csv_accepts_close_only(tmp_path: Path):
    path = tmp_path / "prices_close_only.csv"
    pd.DataFrame(
        [
            {"ticker": "600519", "date": "2024-01-02", "close": 100},
        ]
    ).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    bar = prices["600519"][0]
    assert bar.open == 100.0
    assert bar.high == 100.0
    assert bar.low == 100.0


def test_load_from_csv_preserves_ticker_leading_zeroes(tmp_path: Path):
    path = tmp_path / "prices_leading_zeroes.csv"
    pd.DataFrame(
        [
            {"ticker": "000001", "date": "2024-01-02", "close": 10},
        ]
    ).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    assert list(prices) == ["000001"]
    assert prices["000001"][0].ticker == "000001"


def test_load_from_csv_normalizes_dates_before_sorting(tmp_path: Path):
    path = tmp_path / "prices_mixed_dates.csv"
    pd.DataFrame(
        [
            {"ticker": "600519", "date": "2024-1-2", "close": 100},
            {"ticker": "600519", "date": "2024-01-10", "close": 110},
        ]
    ).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    assert [bar.date for bar in prices["600519"]] == ["2024-01-02", "2024-01-10"]
    assert [bar.close for bar in prices["600519"]] == [100.0, 110.0]


def test_load_from_csv_reports_missing_close_value(tmp_path: Path):
    path = tmp_path / "prices_missing_close.csv"
    pd.DataFrame(
        [
            {"ticker": "600519", "date": "2024-01-02", "close": None},
        ]
    ).to_csv(path, index=False)
    with pytest.raises(ValueError, match="close"):
        PriceLoader().load_from_csv(path)


def test_load_from_csv_reports_missing_date_value(tmp_path: Path):
    path = tmp_path / "prices_missing_date.csv"
    pd.DataFrame(
        [
            {"ticker": "600519", "date": None, "close": 100},
        ]
    ).to_csv(path, index=False)
    with pytest.raises(ValueError, match="date"):
        PriceLoader().load_from_csv(path)


def test_load_from_csv_falls_back_for_optional_nan_values(tmp_path: Path):
    path = tmp_path / "prices_optional_nan.csv"
    pd.DataFrame(
        [
            {
                "ticker": "600519",
                "date": "2024-01-02",
                "open": None,
                "high": None,
                "low": None,
                "close": 100,
                "volume": None,
            },
        ]
    ).to_csv(path, index=False)
    prices = PriceLoader().load_from_csv(path)
    bar = prices["600519"][0]
    assert bar.open == 100.0
    assert bar.high == 100.0
    assert bar.low == 100.0
    assert bar.volume == 0.0


def test_load_from_csv_reports_missing_columns(tmp_path: Path):
    path = tmp_path / "bad_prices.csv"
    pd.DataFrame([{"ticker": "600519", "date": "2024-01-02"}]).to_csv(
        path, index=False
    )
    with pytest.raises(ValueError, match="Missing price columns: close"):
        PriceLoader().load_from_csv(path)


def test_load_from_fetchers_uses_default_registered_fetcher(monkeypatch):
    class FakeFetcher:
        def get_stock_data(self, ticker: str, start_date: str, end_date: str):
            return pd.DataFrame(
                [
                    {"date": "2024-01-02", "close": 10},
                ]
            )

    module = ModuleType("data.fetchers.efinance_fetcher")
    module.EfinanceFetcher = FakeFetcher
    monkeypatch.setitem(sys.modules, "data.fetchers.efinance_fetcher", module)

    prices = PriceLoader().load_from_fetchers(["000001"], "2024-01-01", "2024-01-31")

    assert list(prices) == ["000001"]
    assert prices["000001"][0].close == 10.0


def test_load_from_fetchers_uses_custom_manager_without_overwriting_it():
    class FakeFetcher:
        def get_stock_data(self, ticker: str, start_date: str, end_date: str):
            return pd.DataFrame(
                [
                    {"date": "2024-01-02", "close": 10},
                ]
            )

    class FakeManager:
        def __init__(self):
            self.calls = []

        def fetch_stock_data(self, ticker: str, start_date: str, end_date: str):
            self.calls.append((ticker, start_date, end_date))
            data = FakeFetcher().get_stock_data(ticker, start_date, end_date)
            return FetchResult(
                data=data,
                source="fake",
                attempts=[SourceAttempt("fake", "success", rows=len(data))],
            )

    manager = FakeManager()
    loader = PriceLoader(manager=manager)
    prices = loader.load_from_fetchers(
        ["000001"], "2024-01-01", "2024-01-31"
    )

    assert manager.calls == [("000001", "2024-01-01", "2024-01-31")]
    assert list(prices) == ["000001"]
    assert prices["000001"][0].close == 10.0
    assert loader.last_audit["000001"] == {
        "source": "fake",
        "attempts": [{"source": "fake", "status": "success", "rows": 1}],
    }


def test_load_from_fetchers_records_fallback_audit_attempts():
    class FakeManager:
        def fetch_stock_data(self, ticker: str, start_date: str, end_date: str):
            data = pd.DataFrame(
                [
                    {"date": "2024-01-02", "close": 10},
                ]
            )
            return FetchResult(
                data=data,
                source="akshare",
                attempts=[
                    SourceAttempt("efinance", "failed", error="network timeout"),
                    SourceAttempt("akshare", "success", rows=len(data)),
                ],
            )

    loader = PriceLoader(manager=FakeManager())
    prices = loader.load_from_fetchers(["000001"], "2024-01-01", "2024-01-31")

    assert prices["000001"][0].close == 10.0
    assert loader.last_audit["000001"] == {
        "source": "akshare",
        "attempts": [
            {"source": "efinance", "status": "failed", "error": "network timeout"},
            {"source": "akshare", "status": "success", "rows": 1},
        ],
    }


def test_load_from_fetchers_supports_legacy_custom_manager():
    class FakeFetcher:
        def get_stock_data(self, ticker: str, start_date: str, end_date: str):
            return pd.DataFrame(
                [
                    {"date": "2024-01-02", "close": 10},
                ]
            )

    class LegacyManager:
        def __init__(self):
            self.calls = []

        def get_fetcher(self, ticker: str):
            self.calls.append(ticker)
            return FakeFetcher()

    manager = LegacyManager()
    loader = PriceLoader(manager=manager)
    prices = loader.load_from_fetchers(
        ["000001"], "2024-01-01", "2024-01-31"
    )

    assert manager.calls == ["000001"]
    assert list(prices) == ["000001"]
    assert prices["000001"][0].close == 10.0
    assert loader.last_audit["000001"] == {
        "source": "FakeFetcher",
        "attempts": [{"source": "FakeFetcher", "status": "success", "rows": 1}],
    }
