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
        df = pd.read_csv(path)
        missing = sorted(REQUIRED_SIGNAL_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing signal columns: {', '.join(missing)}")

        records = []
        for row in df.to_dict(orient="records"):
            action = self._normalize_action(row["action"])
            records.append(
                SignalRecord(
                    ticker=str(row["ticker"]),
                    trade_date=str(row["trade_date"]),
                    action=action,
                    position_size=float(row.get("position_size", 0.05) or 0.05),
                    confidence=float(row.get("confidence", 0.0) or 0.0),
                    metadata={"source": "csv"},
                )
            )
        return sorted(records, key=lambda s: (s.trade_date, s.ticker))

    def _normalize_action(self, value: object) -> Action:
        action = str(value or "HOLD").upper()
        if action not in VALID_ACTIONS:
            raise ValueError(f"Invalid signal action: {value}")
        return action  # type: ignore[return-value]
