from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from agents.common.states import BacktestMetrics
from backtest.types import EquityPoint, TradeRecord

TRADE_COLUMNS = [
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
EQUITY_COLUMNS = ["date", "cash", "position_value", "total_value", "drawdown"]


def trade_records_and_equity_from_details(
    details: dict | None,
) -> tuple[list[TradeRecord], list[EquityPoint]]:
    """将 BacktestMetrics.details 中的 trades / equity_curve（dict 列表）转为 dataclass。"""
    if not details:
        return [], []
    trades_raw = details.get("trades") or []
    equity_raw = details.get("equity_curve") or []
    trades = [TradeRecord(**row) for row in trades_raw]
    equity = [EquityPoint(**row) for row in equity_raw]
    return trades, equity


class BacktestReporter:
    def __init__(self, output_dir: str | Path):
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def write_all(
        self,
        metrics: BacktestMetrics,
        trades: list[TradeRecord],
        equity_curve: list[EquityPoint],
        params: dict,
    ) -> dict[str, Path]:
        markdown = self._output_dir / "backtest_report.md"
        summary_json = self._output_dir / "backtest_summary.json"
        trades_csv = self._output_dir / "trades.csv"
        equity_csv = self._output_dir / "equity_curve.csv"

        markdown.write_text(self._render_markdown(metrics, params), encoding="utf-8")
        summary_json.write_text(
            json.dumps({"params": params, "metrics": asdict(metrics)}, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        pd.DataFrame([asdict(trade) for trade in trades], columns=TRADE_COLUMNS).to_csv(trades_csv, index=False)
        pd.DataFrame([asdict(point) for point in equity_curve], columns=EQUITY_COLUMNS).to_csv(equity_csv, index=False)
        return {
            "markdown": markdown,
            "summary_json": summary_json,
            "trades_csv": trades_csv,
            "equity_csv": equity_csv,
        }

    def _render_markdown(self, metrics: BacktestMetrics, params: dict) -> str:
        details = metrics.details or {}
        annual_return = details.get("annual_return", 0.0)
        final_capital = details.get("final_capital", 0.0)
        annual_unreliable = details.get("annual_return_unreliable") is True
        annual_suffix = "（区间过短，仅供参考）" if annual_unreliable else ""
        run_id = params.get("run_id") or "未记录"
        data_sources = params.get("data_sources") or details.get("data_sources") or {}
        data_sources_text = json.dumps(data_sources, ensure_ascii=False, default=str)
        return "\n".join(
            [
                "# 回测报告",
                "",
                "## 运行审计",
                "",
                f"- 运行 ID：`{run_id}`",
                f"- 数据来源审计：`{data_sources_text}`",
                "",
                "## 回测摘要",
                "",
                f"- 股票/组合：`{metrics.ticker}`",
                f"- 回测区间：`{metrics.period}`",
                f"- 最终资金：`{final_capital:,.2f}`",
                f"- 总收益率：`{metrics.total_return:+.2%}`",
                f"- 年化收益率：`{annual_return:+.2%}`{annual_suffix}",
                f"- 最大回撤：`{metrics.max_drawdown:.2%}`",
                f"- 夏普比率：`{metrics.sharpe_ratio:.2f}`",
                f"- 胜率：`{metrics.win_rate:.2%}`",
                f"- 交易次数：`{metrics.trade_count}`",
                "",
                "## 参数配置",
                "",
                "```json",
                json.dumps(params, ensure_ascii=False, indent=2, default=str),
                "```",
                "",
                "## 风险说明",
                "",
                "本项目仅供学习和研究使用，回测结果不构成投资建议，也不代表未来收益。",
                "",
            ]
        )
