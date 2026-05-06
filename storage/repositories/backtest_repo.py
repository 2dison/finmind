from sqlalchemy.orm import Session
from storage.models import BacktestResult


class BacktestRepository:
    def __init__(self, session: Session):
        self._session = session

    def save(
        self,
        ticker: str,
        strategy: str,
        period: str,
        metrics_json: dict,
        run_id: str | None = None,
        input_snapshot_json: dict | None = None,
        model_config_json: dict | None = None,
        data_sources_json: dict | None = None,
    ) -> BacktestResult:
        record = BacktestResult(
            ticker=ticker, strategy=strategy, period=period,
            total_return=metrics_json.get("total_return"),
            max_drawdown=metrics_json.get("max_drawdown"),
            sharpe_ratio=metrics_json.get("sharpe_ratio"),
            win_rate=metrics_json.get("win_rate"),
            trade_count=metrics_json.get("trade_count"),
            metrics_json=metrics_json,
            run_id=run_id,
            input_snapshot_json=input_snapshot_json,
            model_config_json=model_config_json,
            data_sources_json=data_sources_json,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def find_by_ticker(self, ticker: str) -> list[BacktestResult]:
        return self._session.query(BacktestResult).filter_by(ticker=ticker).all()

