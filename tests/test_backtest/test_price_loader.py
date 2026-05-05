from pathlib import Path

import pandas as pd
import pytest

from backtest.price_loader import PriceLoader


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


def test_load_from_csv_reports_missing_columns(tmp_path: Path):
    path = tmp_path / "bad_prices.csv"
    pd.DataFrame([{"ticker": "600519", "date": "2024-01-02"}]).to_csv(
        path, index=False
    )
    with pytest.raises(ValueError, match="Missing price columns: close"):
        PriceLoader().load_from_csv(path)
