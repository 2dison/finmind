from __future__ import annotations

from pathlib import Path

import pandas as pd

from backtest.types import PriceBar
from data.base import DataFetcherManager
from data.tools import _register_fetchers

REQUIRED_PRICE_COLUMNS = {"ticker", "date", "close"}


class PriceLoader:
    def __init__(self, manager: DataFetcherManager | None = None):
        self._manager = manager or DataFetcherManager()
        _register_fetchers()

    def load_from_csv(self, path: str | Path) -> dict[str, list[PriceBar]]:
        df = pd.read_csv(path)
        missing = sorted(REQUIRED_PRICE_COLUMNS - set(df.columns))
        if missing:
            raise ValueError(f"Missing price columns: {', '.join(missing)}")
        return self._from_dataframe(df)

    def load_from_fetchers(
        self, tickers: list[str], start_date: str, end_date: str
    ) -> dict[str, list[PriceBar]]:
        result: dict[str, list[PriceBar]] = {}
        for ticker in tickers:
            fetcher = self._manager.get_fetcher(ticker)
            df = fetcher.get_stock_data(ticker, start_date, end_date)
            if df.empty:
                result[ticker] = []
                continue
            if "ticker" not in df.columns:
                df = df.copy()
                df["ticker"] = ticker
            result.update(self._from_dataframe(df))
        return result

    def _from_dataframe(self, df: pd.DataFrame) -> dict[str, list[PriceBar]]:
        normalized = df.copy()
        normalized["date"] = pd.to_datetime(normalized["date"]).dt.strftime("%Y-%m-%d")
        for column in ["open", "high", "low"]:
            if column not in normalized.columns:
                normalized[column] = normalized["close"]
        if "volume" not in normalized.columns:
            normalized["volume"] = 0.0

        prices: dict[str, list[PriceBar]] = {}
        for row in normalized.sort_values(["ticker", "date"]).to_dict(orient="records"):
            ticker = str(row["ticker"])
            prices.setdefault(ticker, []).append(
                PriceBar(
                    ticker=ticker,
                    date=str(row["date"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume", 0.0) or 0.0),
                )
            )
        return prices
