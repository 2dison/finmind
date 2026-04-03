import pandas as pd
from loguru import logger
from data.base import BaseFetcher, REQUIRED_OHLCV_COLUMNS


class AkshareFetcher(BaseFetcher):
    """A鑲?娓偂鏁版嵁婧愶細akshare"""

    def get_stock_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        try:
            import akshare as ak
            df = ak.stock_zh_a_hist(
                symbol=ticker, period="daily",
                start_date=start_date.replace("-", ""),
                end_date=end_date.replace("-", ""),
                adjust="qfq",
            )
            if df is None or df.empty:
                return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)
            column_map = {
                "鏃ユ湡": "date", "寮€鐩?: "open", "鏈€楂?: "high",
                "鏈€浣?: "low", "鏀剁洏": "close", "鎴愪氦閲?: "volume",
            }
            df = df.rename(columns=column_map)
            return df[REQUIRED_OHLCV_COLUMNS].reset_index(drop=True)
        except Exception as e:
            logger.warning(f"AkshareFetcher.get_stock_data failed for {ticker}: {e}")
            return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)

    def get_indicators(self, ticker: str, indicators: list[str], date: str) -> dict:
        return {}

    def get_fundamentals(self, ticker: str) -> dict:
        try:
            import akshare as ak
            df = ak.stock_individual_info_em(symbol=ticker)
            if df is None or df.empty:
                return {}
            return dict(zip(df.iloc[:, 0], df.iloc[:, 1]))
        except Exception as e:
            logger.warning(f"AkshareFetcher.get_fundamentals failed for {ticker}: {e}")
            return {}

    def get_balance_sheet(self, ticker: str) -> dict:
        return {}

    def get_cashflow(self, ticker: str) -> dict:
        return {}

    def get_income_statement(self, ticker: str) -> dict:
        return {}

