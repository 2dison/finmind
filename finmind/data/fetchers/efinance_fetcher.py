import pandas as pd
from loguru import logger
from finmind.data.base import BaseFetcher, REQUIRED_OHLCV_COLUMNS


class EfinanceFetcher(BaseFetcher):
    """A股数据源：efinance"""

    def get_stock_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        try:
            import efinance as ef
            df = ef.stock.get_quote_history(ticker, beg=start_date.replace("-", ""), end=end_date.replace("-", ""))
            if df is None or df.empty:
                return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)
            column_map = {
                "日期": "date", "开盘": "open", "最高": "high",
                "最低": "low", "收盘": "close", "成交量": "volume",
            }
            df = df.rename(columns=column_map)
            return df[REQUIRED_OHLCV_COLUMNS].reset_index(drop=True)
        except Exception as e:
            logger.warning(f"EfinanceFetcher.get_stock_data failed for {ticker}: {e}")
            return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)

    def get_indicators(self, ticker: str, indicators: list[str], date: str) -> dict:
        return {}

    def get_fundamentals(self, ticker: str) -> dict:
        try:
            import efinance as ef
            info = ef.stock.get_base_info(ticker)
            return info.to_dict() if info is not None else {}
        except Exception as e:
            logger.warning(f"EfinanceFetcher.get_fundamentals failed for {ticker}: {e}")
            return {}

    def get_balance_sheet(self, ticker: str) -> dict:
        return {}

    def get_cashflow(self, ticker: str) -> dict:
        return {}

    def get_income_statement(self, ticker: str) -> dict:
        return {}
