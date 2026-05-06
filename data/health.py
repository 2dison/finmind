from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class SourceAttempt:
    source: str
    status: str
    rows: int | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        payload = {"source": self.source, "status": self.status}
        if self.rows is not None:
            payload["rows"] = self.rows
        if self.error:
            payload["error"] = self.error
        return payload


@dataclass(frozen=True)
class FetchResult:
    data: pd.DataFrame
    source: str | None
    attempts: list[SourceAttempt]

    @property
    def audit(self) -> dict:
        return {
            "source": self.source,
            "attempts": [attempt.to_dict() for attempt in self.attempts],
        }
