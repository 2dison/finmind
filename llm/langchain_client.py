from langchain_core.language_models import BaseChatModel


class LangChainClientFactory:
    def __init__(self, provider: str, quick_model: str, deep_model: str, **kwargs):
        self._provider = provider
        self._quick_model = quick_model
        self._deep_model = deep_model
        self._kwargs = kwargs

    def _create(self, model_name: str) -> BaseChatModel:
        if self._provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model_name, **self._kwargs)
        elif self._provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model_name, **self._kwargs)
        elif self._provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(model=model_name, **self._kwargs)
        raise ValueError(f"Unsupported provider: {self._provider}")

    def create_quick(self) -> BaseChatModel:
        return self._create(self._quick_model)

    def create_deep(self) -> BaseChatModel:
        return self._create(self._deep_model)
