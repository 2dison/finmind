from __future__ import annotations

from dataclasses import dataclass
import re

import pandas as pd

MAX_ERROR_LENGTH = 160
_SENSITIVE_ERROR_PATTERN = re.compile(
    r"\b(api[_-]?key|key|token|secret|password)\b\s*[:=]\s*['\"]?[^,\s;'\"}]+",
    re.IGNORECASE,
)


def _redact_sensitive_values(message: str) -> str:
    return _SENSITIVE_ERROR_PATTERN.sub(
        lambda match: f"{match.group(1)}=<redacted>",
        message,
    )


def format_error(error: BaseException | str, max_length: int = MAX_ERROR_LENGTH) -> str:
    if isinstance(error, BaseException):
        message = f"{type(error).__name__}: {error}"
    else:
        message = str(error)
    message = _redact_sensitive_values(message)
    if len(message) > max_length:
        return message[: max_length - 3].rstrip() + "..."
    return message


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
            payload["error"] = format_error(self.error)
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
