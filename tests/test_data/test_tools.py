import json
from unittest.mock import MagicMock


def test_get_stock_data_tool_exists():
    from data.tools import get_stock_data
    assert hasattr(get_stock_data, "invoke")
    assert callable(get_stock_data.invoke)


def test_get_fundamentals_tool_exists():
    from data.tools import get_fundamentals
    assert hasattr(get_fundamentals, "invoke")
    assert callable(get_fundamentals.invoke)


def test_get_news_tool_exists():
    from data.tools import get_news
    assert hasattr(get_news, "invoke")
    assert callable(get_news.invoke)


def test_get_indicators_tool_exists():
    from data.tools import get_indicators
    assert hasattr(get_indicators, "invoke")
    assert callable(get_indicators.invoke)


def test_get_stock_data_returns_json_on_error():
    from data import tools as t
    original_manager = t._manager
    mock_manager = MagicMock()
    mock_manager.get_fetcher.side_effect = RuntimeError("no fetcher")
    t._manager = mock_manager
    try:
        result = t.get_stock_data.invoke({"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31"})
        data = json.loads(result)
        assert "error" in data
    finally:
        t._manager = original_manager

