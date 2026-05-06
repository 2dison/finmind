from __future__ import annotations

from pathlib import Path

import pandas as pd

from backtest.types import PriceBar
from data.base import DataFetcherManager

REQUIRED_PRICE_COLUMNS = {"ticker", "date", "close"}


def _register_default_fetchers(manager: DataFetcherManager) -> None:
    try:
        from data.fetchers.efinance_fetcher import EfinanceFetcher

        manager.register("efinance", EfinanceFetcher)
    except ImportError:
        pass
    try:
        from data.fetchers.akshare_fetcher import AkshareFetcher

        manager.register("akshare", AkshareFetcher)
    except ImportError:
        pass
    try:
        from data.fetchers.yfinance_fetcher import YfinanceFetcher

        manager.register("yfinance", YfinanceFetcher)
    except ImportError:
        pass


def _is_missing(value: object) -> bool:
    return bool(pd.isna(value))


def _float_or_default(value: object, default: float) -> float:
    if _is_missing(value):
        return default
    return float(value)


def _require_float(value: object, column: str, ticker: str, date: str) -> float:
    if _is_missing(value):
        raise ValueError(f"Missing price value for column {column}: {ticker} {date}")
    return float(value)


class PriceLoader:
    def __init__(self, manager: DataFetcherManager | None = None):
        if manager is None:
            manager = DataFetcherManager()
            _register_default_fetchers(manager)
        self._manager = manager
        self.last_audit: dict[str, dict] = {}

    def load_from_csv(self, path: str | Path) -> dict[str, list[PriceBar]]:
        df = pd.read_csv(path, dtype={"ticker": "string"})
        missing = sorted(REQUIRED_PRICE_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing price columns: {', '.join(missing)}")
        return self._from_dataframe(df)

    def load_from_fetchers(
        self, tickers: list[str], start_date: str, end_date: str
    ) -> dict[str, list[PriceBar]]:
        result: dict[str, list[PriceBar]] = {}
        self.last_audit = {}
        for ticker in tickers:
            if hasattr(self._manager, "fetch_stock_data"):
                fetch_result = self._manager.fetch_stock_data(ticker, start_date, end_date)
                df = fetch_result.data
                self.last_audit[ticker] = dict(fetch_result.audit)
            else:
                fetcher = self._manager.get_fetcher(ticker)
                df = fetcher.get_stock_data(ticker, start_date, end_date)
                source = fetcher.__class__.__name__ or "legacy_manager"
                self.last_audit[ticker] = {
                    "source": source,
                    "attempts": [
                        {
                            "source": source,
                            "status": "success",
                            "rows": len(df),
                        }
                    ],
                }
            if df.empty:
                result[ticker] = []
                continue
            if "ticker" not in df.columns:
                df = df.copy()
                df["ticker"] = ticker
            result.update(self._from_dataframe(df))
        return result

    def _from_dataframe(self, df: pd.DataFrame) -> dict[str, list[PriceBar]]:
        missing = sorted(REQUIRED_PRICE_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing price columns: {', '.join(missing)}")

        normalized = df.copy()
        for column in ["open", "high", "low"]:
            if column not in normalized.columns:
                normalized[column] = normalized["close"]
        if "volume" not in normalized.columns:
            normalized["volume"] = 0.0

        missing_date = normalized["date"].apply(_is_missing)
        if missing_date.any():
            ticker = str(normalized.loc[missing_date, "ticker"].iloc[0])
            raise ValueError(f"Missing price value for column date: {ticker}")
        normalized["date"] = pd.to_datetime(normalized["date"]).dt.strftime("%Y-%m-%d")

        prices: dict[str, list[PriceBar]] = {}
        for row in normalized.sort_values(["ticker", "date"]).to_dict(orient="records"):
            ticker = str(row["ticker"])
            date = str(row["date"])
            close = _require_float(row["close"], "close", ticker, date)
            prices.setdefault(ticker, []).append(
                PriceBar(
                    ticker=ticker,
                    date=date,
                    open=_float_or_default(row["open"], close),
                    high=_float_or_default(row["high"], close),
                    low=_float_or_default(row["low"], close),
                    close=close,
                    volume=_float_or_default(row.get("volume", 0.0), 0.0),
                )
            )
        return prices
