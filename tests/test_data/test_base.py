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
