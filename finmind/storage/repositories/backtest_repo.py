from sqlalchemy.orm import Session
from finmind.storage.models import BacktestResult


class BacktestRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(self, ticker: str, strategy: str, period: str,
             metrics_json: dict) -> BacktestResult:
        record = BacktestResult(
            ticker=ticker, strategy=strategy, period=period,
            metrics_json=metrics_json,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def find_by_ticker(self, ticker: str) -> list[BacktestResult]:
        return self._session.query(BacktestResult).filter_by(ticker=ticker).all()
