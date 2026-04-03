import pytest
from unittest.mock import patch, MagicMock
from finmind.llm.litellm_client import LiteLLMClient


def test_complete_returns_content():
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "This is a test response"
    with patch("litellm.completion", return_value=mock_response):
        client = LiteLLMClient(model="gpt-4.1-mini")
        result = client.complete([{"role": "user", "content": "Hello"}])
    assert result == "This is a test response"


def test_complete_falls_back_on_failure():
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "Fallback response"
    with patch("litellm.completion", side_effect=[Exception("first fail"), mock_response]):
        client = LiteLLMClient(model="primary-model", fallback_models=["fallback-model"])
        result = client.complete([{"role": "user", "content": "Hello"}])
    assert result == "Fallback response"


def test_complete_raises_when_all_fail():
    with patch("litellm.completion", side_effect=Exception("fail")):
        client = LiteLLMClient(model="model1", fallback_models=["model2"])
        with pytest.raises(RuntimeError, match="All LLM models failed"):
            client.complete([{"role": "user", "content": "Hello"}])
