from abc import ABC, abstractmethod


class BaseNewsSearcher(ABC):
    @abstractmethod
    def search_stock_news(self, ticker: str, limit: int = 10) -> list[dict]:
        ...

    @abstractmethod
    def search_market_news(self, keywords: list[str], limit: int = 10) -> list[dict]:
        ...
