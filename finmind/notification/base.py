from abc import ABC, abstractmethod


class BaseChannel(ABC):
    @abstractmethod
    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        ...

    @abstractmethod
    def is_configured(self) -> bool:
        ...
