from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from backtest.types import Action, SignalRecord

REQUIRED_SIGNAL_COLUMNS = {"ticker", "trade_date", "action"}
VALID_ACTIONS = {"BUY", "HOLD", "SELL"}


class SignalLoader:
    def load_from_records(self, records: Iterable[dict]) -> list[SignalRecord]:
        signals: list[SignalRecord] = []
        for record in records:
            decision = record.get("decision_json") or {}
            action = self._normalize_action(decision.get("action", "HOLD"))
            signals.append(
                SignalRecord(
                    ticker=str(record["ticker"]),
                    trade_date=str(record["trade_date"]),
                    action=action,
                    position_size=float(decision.get("position_size", 0.05) or 0.05),
                    confidence=float(decision.get("confidence", 0.0) or 0.0),
                    metadata={"raw_decision": decision},
                )
            )
        return sorted(signals, key=lambda s: (s.trade_date, s.ticker))

    def load_from_csv(self, path: str | Path) -> list[SignalRecord]:
        df = pd.read_csv(path, dtype={"ticker": str, "trade_date": str, "action": str})
        missing = sorted(REQUIRED_SIGNAL_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing signal columns: {', '.join(missing)}")

        records = []
        for row in df.to_dict(orient="records"):
            ticker = str(row["ticker"])
            trade_date = str(row["trade_date"])
            try:
                action = self._normalize_action(row["action"])
            except ValueError as exc:
                raise ValueError(
                    f"{exc} for ticker={ticker} trade_date={trade_date}"
                ) from exc
            records.append(
                SignalRecord(
                    ticker=ticker,
                    trade_date=trade_date,
                    action=action,
                    position_size=self._float_or_default(
                        row.get("position_size"), 0.05
                    ),
                    confidence=self._float_or_default(row.get("confidence"), 0.0),
                    metadata={"source": "csv"},
                )
            )
        return sorted(records, key=lambda s: (s.trade_date, s.ticker))

    def _normalize_action(self, value: object) -> Action:
        action = str(value or "HOLD").upper()
        if action not in VALID_ACTIONS:
            raise ValueError(f"Invalid signal action: {value}")
        return action  # type: ignore[return-value]

    def _float_or_default(self, value: object, default: float) -> float:
        if value is None or pd.isna(value):
            return default
        if isinstance(value, str) and not value.strip():
            return default
        return float(value)
