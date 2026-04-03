from pathlib import Path
import pandas as pd
from loguru import logger


class DataCache:
    def __init__(self, cache_dir: str = "./cache"):
        self._cache_dir = Path(cache_dir)

    def _ohlcv_path(self, ticker: str, market: str) -> Path:
        return self._cache_dir / market / ticker / "ohlcv.parquet"

    def save_ohlcv(self, ticker: str, market: str, df: pd.DataFrame) -> None:
        path = self._ohlcv_path(ticker, market)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path, index=False)
        logger.debug(f"Cached OHLCV for {ticker} ({market})")

    def load_ohlcv(self, ticker: str, market: str) -> pd.DataFrame | None:
        path = self._ohlcv_path(ticker, market)
        if not path.exists():
            return None
        return pd.read_parquet(path)
