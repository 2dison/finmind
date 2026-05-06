from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from storage.models import RunRecord


class RunRepository:
    def __init__(self, session: Session):
        self._session = session

    def create(
        self,
        run_id: str,
        run_type: str,
        status: str,
        input_json: dict,
        config_json: dict,
    ) -> RunRecord:
        record = RunRecord(
            run_id=run_id,
            run_type=run_type,
            status=status,
            input_json=input_json,
            config_json=config_json,
            started_at=datetime.utcnow(),
        )
        self._session.add(record)
        self._session.flush()
        return record

    def get_by_run_id(self, run_id: str) -> RunRecord | None:
        return self._session.query(RunRecord).filter_by(run_id=run_id).one_or_none()

    def finish(
        self,
        run_id: str,
        status: str = "success",
        output_json: dict | None = None,
        artifact_json: dict | None = None,
    ) -> RunRecord:
        record = self._require(run_id)
        record.status = status
        record.output_json = output_json or {}
        record.artifact_json = artifact_json or {}
        record.finished_at = datetime.utcnow()
        self._session.flush()
        return record

    def fail(self, run_id: str, error_message: str) -> RunRecord:
        record = self._require(run_id)
        record.status = "failed"
        record.error_message = error_message
        record.finished_at = datetime.utcnow()
        self._session.flush()
        return record

    def _require(self, run_id: str) -> RunRecord:
        record = self.get_by_run_id(run_id)
        if record is None:
            raise ValueError(f"Run not found: {run_id}")
        return record
