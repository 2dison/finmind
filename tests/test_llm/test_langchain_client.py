import pytest
from unittest.mock import patch, MagicMock
from finmind.llm.langchain_client import LangChainClientFactory


def test_factory_creates_quick_model():
    mock_llm = MagicMock()
    mock_llm.model_name = "gpt-4.1-mini"
    with patch("langchain_openai.ChatOpenAI", return_value=mock_llm):
        factory = LangChainClientFactory(provider="openai", quick_model="gpt-4.1-mini", deep_model="gpt-4.1")
        llm = factory.create_quick()
    assert llm is not None
    assert llm.model_name == "gpt-4.1-mini"


def test_factory_creates_deep_model():
    mock_llm = MagicMock()
    mock_llm.model_name = "gpt-4.1"
    with patch("langchain_openai.ChatOpenAI", return_value=mock_llm):
        factory = LangChainClientFactory(provider="openai", quick_model="gpt-4.1-mini", deep_model="gpt-4.1")
        llm = factory.create_deep()
    assert llm is not None
    assert llm.model_name == "gpt-4.1"


def test_factory_unsupported_provider_raises():
    factory = LangChainClientFactory(provider="unknown", quick_model="m1", deep_model="m2")
    with pytest.raises(ValueError, match="Unsupported provider"):
        factory.create_quick()
