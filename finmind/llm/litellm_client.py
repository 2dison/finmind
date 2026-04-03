import litellm
from loguru import logger


class LiteLLMClient:
    def __init__(self, model: str, fallback_models: list[str] | None = None):
        self._model = model
        self._fallbacks = fallback_models or []

    def complete(self, messages: list[dict], model: str | None = None) -> str:
        target = model or self._model
        models_to_try = [target] + self._fallbacks

        for m in models_to_try:
            try:
                response = litellm.completion(model=m, messages=messages)
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"LiteLLM call to {m} failed: {e}")
                continue

        raise RuntimeError(f"All LLM models failed: {models_to_try}")
