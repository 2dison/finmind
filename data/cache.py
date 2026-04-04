from pathlib import Path
import pandas as pd
from loguru import logger


class DataCache:
    def __init__(self, cache_dir: str = "./cache"):
        self._cache_dir = Path(cache_dir)

    def _ohlcv_path(self, ticker: str, market: str) -> Path:
        return self._cache_dir / market / ticker / "ohlcv.parquet"

    def _ohlcv_fallback_path(self, ticker: str, market: str) -> Path:
        return self._cache_dir / market / ticker / "ohlcv.pkl"

    def save_ohlcv(self, ticker: str, market: str, df: pd.DataFrame) -> None:
        path = self._ohlcv_path(ticker, market)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            df.to_parquet(path, index=False)
        except (ImportError, ModuleNotFoundError):
            fallback = self._ohlcv_fallback_path(ticker, market)
            df.to_pickle(fallback)
        logger.debug(f"Cached OHLCV for {ticker} ({market})")

    def load_ohlcv(self, ticker: str, market: str) -> pd.DataFrame | None:
        path = self._ohlcv_path(ticker, market)
        fallback = self._ohlcv_fallback_path(ticker, market)
        if path.exists():
            try:
                return pd.read_parquet(path)
            except (ImportError, ModuleNotFoundError):
                if fallback.exists():
                    return pd.read_pickle(fallback)
                return None
        if fallback.exists():
            return pd.read_pickle(fallback)
        return None
