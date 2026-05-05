from pathlib import Path

import pandas as pd
import pytest

from backtest.signal_loader import SignalLoader


def test_load_from_records_normalizes_decision_json():
    records = [
        {
            "ticker": "600519",
            "trade_date": "2024-01-02",
            "decision_json": {"action": "BUY", "position_size": 0.12, "confidence": 0.8},
        },
        {
            "ticker": "000858",
            "trade_date": "2024-01-03",
            "decision_json": {"action": "HOLD"},
        },
    ]
    signals = SignalLoader().load_from_records(records)
    assert [s.ticker for s in signals] == ["600519", "000858"]
    assert signals[0].action == "BUY"
    assert signals[0].position_size == 0.12
    assert signals[1].position_size == 0.05


def test_load_from_records_sorts_by_trade_date_then_ticker():
    records = [
        {
            "ticker": "600519",
            "trade_date": "2024-01-03",
            "decision_json": {"action": "BUY"},
        },
        {
            "ticker": "000001",
            "trade_date": "2024-01-02",
            "decision_json": {"action": "HOLD"},
        },
        {
            "ticker": "000858",
            "trade_date": "2024-01-02",
            "decision_json": {"action": "SELL"},
        },
    ]
    signals = SignalLoader().load_from_records(records)
    assert [(s.trade_date, s.ticker) for s in signals] == [
        ("2024-01-02", "000001"),
        ("2024-01-02", "000858"),
        ("2024-01-03", "600519"),
    ]


def test_load_from_csv_requires_minimum_columns(tmp_path: Path):
    path = tmp_path / "signals.csv"
    pd.DataFrame(
        [
            {
                "ticker": "600519",
                "trade_date": "2024-01-02",
                "action": "BUY",
                "position_size": 0.1,
                "confidence": 0.7,
            },
        ]
    ).to_csv(path, index=False)
    signals = SignalLoader().load_from_csv(path)
    assert len(signals) == 1
    assert signals[0].ticker == "600519"
    assert signals[0].action == "BUY"


def test_load_from_csv_uses_defaults_for_empty_optional_fields(tmp_path: Path):
    path = tmp_path / "signals_with_empty_fields.csv"
    pd.DataFrame(
        [
            {
                "ticker": "600519",
                "trade_date": "2024-01-02",
                "action": "BUY",
                "position_size": "",
                "confidence": None,
            },
        ]
    ).to_csv(path, index=False)
    signals = SignalLoader().load_from_csv(path)
    assert signals[0].position_size == 0.05
    assert signals[0].confidence == 0.0


def test_load_from_csv_sorts_by_trade_date_then_ticker(tmp_path: Path):
    path = tmp_path / "unsorted_signals.csv"
    pd.DataFrame(
        [
            {"ticker": "600519", "trade_date": "2024-01-03", "action": "BUY"},
            {"ticker": "000858", "trade_date": "2024-01-02", "action": "SELL"},
            {"ticker": "000001", "trade_date": "2024-01-02", "action": "HOLD"},
        ]
    ).to_csv(path, index=False)
    signals = SignalLoader().load_from_csv(path)
    assert [(s.trade_date, s.ticker) for s in signals] == [
        ("2024-01-02", "000001"),
        ("2024-01-02", "000858"),
        ("2024-01-03", "600519"),
    ]


def test_load_from_csv_reports_missing_columns(tmp_path: Path):
    path = tmp_path / "bad_signals.csv"
    pd.DataFrame([{"ticker": "600519", "action": "BUY"}]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Missing signal columns: trade_date"):
        SignalLoader().load_from_csv(path)


def test_load_from_csv_reports_invalid_action_with_row_context(tmp_path: Path):
    path = tmp_path / "bad_action_signals.csv"
    pd.DataFrame(
        [
            {
                "ticker": "600519",
                "trade_date": "2024-01-02",
                "action": "BOGUS",
            },
        ]
    ).to_csv(path, index=False)
    with pytest.raises(
        ValueError,
        match="Invalid signal action: BOGUS.*ticker=600519.*trade_date=2024-01-02",
    ):
        SignalLoader().load_from_csv(path)
