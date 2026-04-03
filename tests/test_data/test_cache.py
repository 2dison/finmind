import pandas as pd
from finmind.data.cache import DataCache


def test_cache_write_and_read(tmp_path):
    cache = DataCache(cache_dir=str(tmp_path))
    df = pd.DataFrame({"date": ["2024-01-01"], "close": [100.0]})
    cache.save_ohlcv("600519", "CN", df)
    loaded = cache.load_ohlcv("600519", "CN")
    assert loaded is not None
    assert len(loaded) == 1


def test_cache_miss_returns_none(tmp_path):
    cache = DataCache(cache_dir=str(tmp_path))
    assert cache.load_ohlcv("AAPL", "US") is None
