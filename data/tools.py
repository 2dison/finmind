import json
from langchain_core.tools import tool
from data.base import DataFetcherManager
from data.health import format_error

_manager = DataFetcherManager()


def _register_fetchers():
    try:
        from data.fetchers.efinance_fetcher import EfinanceFetcher
        _manager.register("efinance", EfinanceFetcher)
    except ImportError:
        pass
    try:
        from data.fetchers.akshare_fetcher import AkshareFetcher
        _manager.register("akshare", AkshareFetcher)
    except ImportError:
        pass
    try:
        from data.fetchers.yfinance_fetcher import YfinanceFetcher
        _manager.register("yfinance", YfinanceFetcher)
    except ImportError:
        pass


_register_fetchers()


@tool
def get_stock_data(ticker: str, start_date: str, end_date: str) -> str:
    """获取股票历史 K 线数据，返回 JSON 格式的 OHLCV 数据"""
    try:
        result = _manager.fetch_stock_data(ticker, start_date, end_date)
        df = result.data
        if df.empty:
            return json.dumps(
                {"error": f"No data found for {ticker}", "data": [], "audit": result.audit}
            )
        payload = {
            "data": json.loads(df.tail(30).to_json(orient="records", force_ascii=False)),
            "audit": result.audit,
        }
        return json.dumps(payload, ensure_ascii=False, default=str)
    except Exception as e:
        return json.dumps({"error": format_error(e), "data": []})


@tool
def get_fundamentals(ticker: str) -> str:
    """获取股票基本面数据，包括市盈率、市净率、ROE 等财务指标"""
    try:
        fetcher = _manager.get_fetcher(ticker)
        data = fetcher.get_fundamentals(ticker)
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception as e:
        return json.dumps({"error": format_error(e)})


@tool
def get_news(ticker: str, limit: int = 10) -> str:
    """搜索股票相关新闻，返回最新的新闻标题和摘要"""
    try:
        import os
        tavily_key = os.getenv("TAVILY_API_KEY")
        if tavily_key:
            from tavily import TavilyClient
            client = TavilyClient(api_key=tavily_key)
            results = client.search(f"{ticker} stock news analysis", max_results=limit)
            return json.dumps(results.get("results", []), ensure_ascii=False, default=str)
        return json.dumps({"message": "No news search configured", "ticker": ticker})
    except Exception as e:
        return json.dumps({"error": format_error(e)})


@tool
def get_indicators(ticker: str, indicators: str, date: str) -> str:
    """获取技术指标数据，indicators 用逗号分隔，如 'RSI,MACD,KDJ'"""
    try:
        indicator_list = [i.strip() for i in indicators.split(",")]
        fetcher = _manager.get_fetcher(ticker)
        data = fetcher.get_indicators(ticker, indicator_list, date)
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception as e:
        return json.dumps({"error": format_error(e)})


@tool
def get_balance_sheet(ticker: str) -> str:
    """获取股票资产负债表数据"""
    try:
        fetcher = _manager.get_fetcher(ticker)
        data = fetcher.get_balance_sheet(ticker)
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception as e:
        return json.dumps({"error": format_error(e)})


@tool
def get_income_statement(ticker: str) -> str:
    """获取股票利润表数据"""
    try:
        fetcher = _manager.get_fetcher(ticker)
        data = fetcher.get_income_statement(ticker)
        return json.dumps(data, ensure_ascii=False, default=str)
    except Exception as e:
        return json.dumps({"error": format_error(e)})
