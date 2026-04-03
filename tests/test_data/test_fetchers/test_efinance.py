import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from finmind.data.fetchers.efinance_fetcher import EfinanceFetcher
from finmind.data.base import REQUIRED_OHLCV_COLUMNS


def test_get_stock_data_returns_dataframe():
    mock_df = pd.DataFrame({
        "日期": ["2024-01-15"],
        "开盘": [1800.0],
        "最高": [1830.0],
        "最低": [1790.0],
        "收盘": [1820.0],
        "成交量": [12345],
    })
    with patch("efinance.stock.get_quote_history", return_value=mock_df):
        fetcher = EfinanceFetcher()
        result = fetcher.get_stock_data("600519", "2024-01-01", "2024-01-31")
    assert isinstance(result, pd.DataFrame)
    for col in REQUIRED_OHLCV_COLUMNS:
        assert col in result.columns


def test_get_stock_data_handles_error():
    with patch("efinance.stock.get_quote_history", side_effect=Exception("network error")):
        fetcher = EfinanceFetcher()
        result = fetcher.get_stock_data("600519", "2024-01-01", "2024-01-31")
    assert isinstance(result, pd.DataFrame)
    assert result.empty
