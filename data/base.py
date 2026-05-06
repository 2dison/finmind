import re
from abc import ABC, abstractmethod
import pandas as pd
from loguru import logger

from data.health import FetchResult, SourceAttempt, format_error

REQUIRED_OHLCV_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def detect_market(ticker: str, market: str = "auto") -> str:
    if market != "auto":
        return market.upper()
    if re.match(r'^[A-Za-z]+$', ticker):
        return "US"
    if re.match(r'^[036]\d{5}$', ticker):
        return "CN"
    if re.match(r'^\d{5}$', ticker):
        return "HK"
    raise ValueError(
        f"Cannot auto-detect market for ticker '{ticker}'. "
        f"Pass market='CN'/'HK'/'US' explicitly."
    )


class BaseFetcher(ABC):
    @abstractmethod
    def get_stock_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        ...

    @abstractmethod
    def get_indicators(self, ticker: str, indicators: list[str], date: str) -> dict:
        ...

    @abstractmethod
    def get_fundamentals(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_balance_sheet(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_cashflow(self, ticker: str) -> dict:
        ...

    @abstractmethod
    def get_income_statement(self, ticker: str) -> dict:
        ...


class DataFetcherManager:
    def __init__(self, vendor_config: dict[str, list[str]] | None = None):
        self._vendor_config = vendor_config or {
            "CN": ["efinance", "akshare"],
            "HK": ["yfinance"],
            "US": ["yfinance"],
        }
        self._fetcher_registry: dict[str, type[BaseFetcher]] = {}

    def register(self, name: str, fetcher_cls: type[BaseFetcher]):
        self._fetcher_registry[name] = fetcher_cls

    def get_fetcher(self, ticker: str, market: str = "auto") -> BaseFetcher:
        detected = detect_market(ticker, market)
        vendors = self._vendor_config.get(detected, [])
        for vendor in vendors:
            cls = self._fetcher_registry.get(vendor)
            if cls is not None:
                logger.debug(f"Using {vendor} fetcher for {ticker} ({detected})")
                return cls()
        raise RuntimeError(
            f"No available fetcher for {ticker} (market={detected}). "
            f"Configured vendors: {vendors}"
        )

    def get_fetcher_candidates(
        self, ticker: str, market: str = "auto"
    ) -> list[tuple[str, BaseFetcher]]:
        detected = detect_market(ticker, market)
        vendors = self._vendor_config.get(detected, [])
        candidates: list[tuple[str, BaseFetcher]] = []
        for vendor in vendors:
            cls = self._fetcher_registry.get(vendor)
            if cls is not None:
                candidates.append((vendor, cls()))
        return candidates

    def fetch_stock_data(
        self,
        ticker: str,
        start_date: str,
        end_date: str,
        market: str = "auto",
    ) -> FetchResult:
        attempts: list[SourceAttempt] = []
        last_empty: tuple[str, pd.DataFrame] | None = None
        for vendor, fetcher in self.get_fetcher_candidates(ticker, market):
            try:
                df = fetcher.get_stock_data(ticker, start_date, end_date)
                rows = len(df)
                if df.empty:
                    attempts.append(SourceAttempt(source=vendor, status="empty", rows=rows))
                    last_empty = (vendor, df)
                    continue
                attempts.append(SourceAttempt(source=vendor, status="success", rows=rows))
                return FetchResult(data=df, source=vendor, attempts=attempts)
            except Exception as exc:
                error = format_error(exc)
                attempts.append(SourceAttempt(source=vendor, status="failed", error=error))
                logger.warning(f"{vendor} fetch failed for {ticker}: {error}")

        if last_empty is not None:
            vendor, df = last_empty
            return FetchResult(data=df, source=vendor, attempts=attempts)

        raise RuntimeError(
            f"No data source succeeded for {ticker}: "
            f"{[attempt.to_dict() for attempt in attempts]}"
        )
