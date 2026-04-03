import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from data.fetchers.efinance_fetcher import EfinanceFetcher
from data.base import REQUIRED_OHLCV_COLUMNS


def test_get_stock_data_returns_dataframe():
    mock_df = pd.DataFrame({
        "鏃ユ湡": ["2024-01-15"],
        "寮€鐩?: [1800.0],
        "鏈€楂?: [1830.0],
        "鏈€浣?: [1790.0],
        "鏀剁洏": [1820.0],
        "鎴愪氦閲?: [12345],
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

