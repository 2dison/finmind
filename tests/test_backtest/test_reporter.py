import json
from pathlib import Path

import pandas as pd

from agents.common.states import BacktestMetrics
from backtest.reporter import BacktestReporter
from backtest.types import EquityPoint, TradeRecord


def test_reporter_writes_markdown_json_and_csv(tmp_path: Path):
    metrics = BacktestMetrics("600519", "2024-01-02 ~ 2024-01-05", 0.1, 0.02, 1.2, 0.5, 1, {"final_capital": 110000})
    trades = [TradeRecord("600519", "2024-01-02", "2024-01-05", 100, 110, "BUY", 0.1, 100, 1000, 0.1, "fixed_days")]
    curve = [
        EquityPoint("START", 100000, 0, 100000, 0),
        EquityPoint("2024-01-05", 101000, 0, 101000, 0),
    ]
    run_id = "backtest_20260506_101500_abcd1234"
    paths = BacktestReporter(tmp_path).write_all(
        metrics,
        trades,
        curve,
        {"ticker": "600519", "run_id": run_id},
    )
    assert paths["markdown"].exists()
    assert paths["summary_json"].exists()
    assert paths["trades_csv"].exists()
    assert paths["equity_csv"].exists()

    summary = json.loads(paths["summary_json"].read_text(encoding="utf-8"))
    assert summary["params"] == {"ticker": "600519", "run_id": run_id}
    assert summary["metrics"]["ticker"] == "600519"
    assert summary["metrics"]["total_return"] == 0.1
    assert summary["metrics"]["details"]["final_capital"] == 110000

    trades_frame = pd.read_csv(paths["trades_csv"])
    assert list(trades_frame.columns) == [
        "ticker",
        "entry_date",
        "exit_date",
        "entry_price",
        "exit_price",
        "action",
        "position_size",
        "shares",
        "pnl",
        "pnl_pct",
        "exit_reason",
    ]
    assert str(trades_frame.loc[0, "ticker"]) == "600519"
    assert trades_frame.loc[0, "action"] == "BUY"
    assert trades_frame.loc[0, "pnl"] == 1000

    equity_frame = pd.read_csv(paths["equity_csv"])
    assert list(equity_frame.columns) == ["date", "cash", "position_value", "total_value", "drawdown"]
    assert equity_frame.loc[1, "date"] == "2024-01-05"
    assert equity_frame.loc[1, "total_value"] == 101000

    markdown = paths["markdown"].read_text(encoding="utf-8")
    assert "## 运行审计" in markdown
    assert run_id in markdown
    assert "回测摘要" in markdown
    assert "参数配置" in markdown
    assert "600519" in markdown
    assert "+10.00%" in markdown
    assert "110,000.00" in markdown
    assert "区间过短" not in markdown


def test_reporter_markdown_warns_short_period_annual_return(tmp_path: Path):
    metrics = BacktestMetrics(
        "600519",
        "2024-01-02 ~ 2024-01-05",
        0.1,
        0.02,
        1.2,
        0.5,
        1,
        {"final_capital": 110000, "annual_return": 0.25, "annual_return_unreliable": True},
    )
    md = BacktestReporter(tmp_path)._render_markdown(metrics, {})
    assert "年化收益率：`+25.00%`（区间过短，仅供参考）" in md


def test_reporter_writes_empty_csv_schemas(tmp_path: Path):
    metrics = BacktestMetrics("600519", "2024-01-02 ~ 2024-01-05", 0.0, 0.0, 0.0, 0.0, 0)

    paths = BacktestReporter(tmp_path).write_all(metrics, [], [], {"ticker": "600519"})

    trades_frame = pd.read_csv(paths["trades_csv"])
    assert list(trades_frame.columns) == [
        "ticker",
        "entry_date",
        "exit_date",
        "entry_price",
        "exit_price",
        "action",
        "position_size",
        "shares",
        "pnl",
        "pnl_pct",
        "exit_reason",
    ]
    assert trades_frame.empty

    equity_frame = pd.read_csv(paths["equity_csv"])
    assert list(equity_frame.columns) == ["date", "cash", "position_value", "total_value", "drawdown"]
    assert equity_frame.empty
