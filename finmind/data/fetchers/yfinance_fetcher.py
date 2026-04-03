import pandas as pd
from loguru import logger
from finmind.data.base import BaseFetcher, REQUIRED_OHLCV_COLUMNS


class YfinanceFetcher(BaseFetcher):
    """港美股数据源：yfinance"""

    def get_stock_data(self, ticker: str, start_date: str, end_date: str) -> pd.DataFrame:
        try:
            import yfinance as yf
            df = yf.download(ticker, start=start_date, end=end_date, progress=False, auto_adjust=True)
            if df is None or df.empty:
                return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)
            df = df.reset_index()
            df.columns = [c.lower() if isinstance(c, str) else c[0].lower() for c in df.columns]
            df = df.rename(columns={"index": "date"})
            if "date" not in df.columns and "datetime" in df.columns:
                df = df.rename(columns={"datetime": "date"})
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
            available = [c for c in REQUIRED_OHLCV_COLUMNS if c in df.columns]
            missing = [c for c in REQUIRED_OHLCV_COLUMNS if c not in df.columns]
            for col in missing:
                df[col] = None
            return df[REQUIRED_OHLCV_COLUMNS].reset_index(drop=True)
        except Exception as e:
            logger.warning(f"YfinanceFetcher.get_stock_data failed for {ticker}: {e}")
            return pd.DataFrame(columns=REQUIRED_OHLCV_COLUMNS)

    def get_indicators(self, ticker: str, indicators: list[str], date: str) -> dict:
        return {}

    def get_fundamentals(self, ticker: str) -> dict:
        try:
            import yfinance as yf
            t = yf.Ticker(ticker)
            info = t.info or {}
            return info
        except Exception as e:
            logger.warning(f"YfinanceFetcher.get_fundamentals failed for {ticker}: {e}")
            return {}

    def get_balance_sheet(self, ticker: str) -> dict:
        try:
            import yfinance as yf
            t = yf.Ticker(ticker)
            df = t.balance_sheet
            return df.to_dict() if df is not None and not df.empty else {}
        except Exception as e:
            logger.warning(f"YfinanceFetcher.get_balance_sheet failed for {ticker}: {e}")
            return {}

    def get_cashflow(self, ticker: str) -> dict:
        try:
            import yfinance as yf
            t = yf.Ticker(ticker)
            df = t.cashflow
            return df.to_dict() if df is not None and not df.empty else {}
        except Exception as e:
            logger.warning(f"YfinanceFetcher.get_cashflow failed for {ticker}: {e}")
            return {}

    def get_income_statement(self, ticker: str) -> dict:
        try:
            import yfinance as yf
            t = yf.Ticker(ticker)
            df = t.income_stmt
            return df.to_dict() if df is not None and not df.empty else {}
        except Exception as e:
            logger.warning(f"YfinanceFetcher.get_income_statement failed for {ticker}: {e}")
            return {}
