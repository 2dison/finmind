from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

from storage.repositories.run_repo import RunRepository

SECRET_MARKERS = ("key", "token", "secret", "password")
REDACTED_VALUE = "***REDACTED***"


def generate_run_id(run_type: str) -> str:
    safe_run_type = run_type.replace("_", "-")
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    suffix = uuid4().hex[:8]
    return f"{safe_run_type}_{stamp}_{suffix}"


def sanitize_config(value):
    if isinstance(value, dict):
        sanitized = {}
        for key, item in value.items():
            if _should_redact_config_value(key, item):
                sanitized[key] = REDACTED_VALUE
            else:
                sanitized[key] = sanitize_config(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_config(item) for item in value]
    return value


def _should_redact_config_value(key: str, value) -> bool:
    normalized_key = key.lower()
    if any(marker in normalized_key for marker in SECRET_MARKERS):
        return True
    if normalized_key == "database_url":
        return True
    return (
        isinstance(value, str)
        and normalized_key.endswith("_url")
        and "://" in value
        and "@" in value
    )


@dataclass
class RunContext:
    repo: RunRepository
    run_type: str
    input_json: dict
    config_json: dict
    run_id: str | None = None
    _finalized: bool = field(default=False, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.run_id is None:
            self.run_id = generate_run_id(self.run_type)

    def start(self) -> str:
        assert self.run_id is not None
        self.repo.create(
            run_id=self.run_id,
            run_type=self.run_type,
            status="running",
            input_json=self.input_json,
            config_json=sanitize_config(self.config_json),
        )
        return self.run_id

    def finish(
        self,
        output_json: dict | None = None,
        artifact_json: dict | None = None,
    ) -> None:
        assert self.run_id is not None
        self._ensure_not_finalized()
        self.repo.finish(
            self.run_id,
            status="success",
            output_json=output_json or {},
            artifact_json=artifact_json or {},
        )
        self._finalized = True

    def fail(self, exc: BaseException) -> None:
        assert self.run_id is not None
        self._ensure_not_finalized()
        self.repo.fail(self.run_id, str(exc))
        self._finalized = True

    def _ensure_not_finalized(self) -> None:
        if self._finalized:
            raise RuntimeError(f"Run {self.run_id} is already finalized")
