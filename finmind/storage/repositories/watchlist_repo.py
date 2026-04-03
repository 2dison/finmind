from sqlalchemy.orm import Session
from finmind.storage.models import Watchlist


class WatchlistRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, ticker: str, market: str, tags: list[str] | None = None) -> Watchlist:
        item = Watchlist(ticker=ticker, market=market, tags=tags or [])
        self._session.add(item)
        self._session.flush()
        return item

    def list_all(self) -> list[Watchlist]:
        return self._session.query(Watchlist).all()

    def list_by_market(self, market: str) -> list[Watchlist]:
        return self._session.query(Watchlist).filter_by(market=market).all()

    def remove(self, ticker: str) -> None:
        self._session.query(Watchlist).filter_by(ticker=ticker).delete()
