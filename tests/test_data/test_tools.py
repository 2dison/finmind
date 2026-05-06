import json
from unittest.mock import MagicMock

import pandas as pd

from data.health import FetchResult, SourceAttempt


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
    mock_manager.fetch_stock_data.side_effect = RuntimeError("no fetcher")
    t._manager = mock_manager
    try:
        result = t.get_stock_data.invoke({"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31"})
        data = json.loads(result)
        assert "error" in data
    finally:
        t._manager = original_manager


def test_get_stock_data_returns_data_list_and_audit_on_success():
    from data import tools as t

    original_manager = t._manager
    mock_manager = MagicMock()
    mock_manager.fetch_stock_data.return_value = FetchResult(
        data=pd.DataFrame([{"date": "2024-01-02", "close": 10.0}]),
        source="efinance",
        attempts=[SourceAttempt("efinance", "success", rows=1)],
    )
    t._manager = mock_manager
    try:
        result = t.get_stock_data.invoke(
            {"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31"}
        )
        data = json.loads(result)
        assert data["data"] == [{"date": "2024-01-02", "close": 10.0}]
        assert data["audit"]["source"] == "efinance"
        assert data["audit"]["attempts"][0]["rows"] == 1
    finally:
        t._manager = original_manager


def test_get_stock_data_returns_stable_empty_payload_with_audit():
    from data import tools as t

    original_manager = t._manager
    mock_manager = MagicMock()
    mock_manager.fetch_stock_data.return_value = FetchResult(
        data=pd.DataFrame(),
        source="akshare",
        attempts=[SourceAttempt("akshare", "empty", rows=0)],
    )
    t._manager = mock_manager
    try:
        result = t.get_stock_data.invoke(
            {"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31"}
        )
        data = json.loads(result)
        assert data["data"] == []
        assert data["audit"]["attempts"][0]["status"] == "empty"
        assert "error" in data
    finally:
        t._manager = original_manager


def test_get_stock_data_redacts_error_payload():
    from data import tools as t

    original_manager = t._manager
    mock_manager = MagicMock()
    mock_manager.fetch_stock_data.side_effect = RuntimeError(
        "password=super-secret-value " + "x" * 300
    )
    t._manager = mock_manager
    try:
        result = t.get_stock_data.invoke(
            {"ticker": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31"}
        )
        data = json.loads(result)
        assert "super-secret-value" not in data["error"]
        assert "password=<redacted>" in data["error"]
        assert len(data["error"]) <= 160
    finally:
        t._manager = original_manager

