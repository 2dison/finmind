from datetime import date
from sqlalchemy.orm import Session
from storage.models import AnalysisRecord


class AnalysisRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(
        self,
        ticker: str,
        trade_date: date,
        mode: str,
        signals_json: list,
        decision_json: dict,
        report_md: str,
        run_id: str | None = None,
        input_snapshot_json: dict | None = None,
        model_config_json: dict | None = None,
        data_sources_json: dict | None = None,
    ) -> AnalysisRecord:
        record = AnalysisRecord(
            ticker=ticker,
            trade_date=trade_date,
            mode=mode,
            signals_json=signals_json,
            decision_json=decision_json,
            report_md=report_md,
            run_id=run_id,
            input_snapshot_json=input_snapshot_json,
            model_config_json=model_config_json,
            data_sources_json=data_sources_json,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def find_by_ticker(self, ticker: str) -> list[AnalysisRecord]:
        return self._session.query(AnalysisRecord).filter_by(ticker=ticker).all()

    def find_by_date(self, trade_date: date) -> list[AnalysisRecord]:
        return self._session.query(AnalysisRecord).filter_by(trade_date=trade_date).all()

