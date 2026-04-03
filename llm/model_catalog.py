MODEL_CATALOG = {
    "openai": {
        "quick": ["gpt-4.1-mini", "gpt-4.1-nano", "gpt-4o-mini"],
        "deep": ["gpt-4.1", "gpt-4o"],
    },
    "anthropic": {
        "quick": ["claude-3-5-haiku-20241022", "claude-3-haiku-20240307"],
        "deep": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229"],
    },
    "google": {
        "quick": ["gemini-2.0-flash", "gemini-1.5-flash"],
        "deep": ["gemini-2.0-pro", "gemini-1.5-pro"],
    },
    "xai": {
        "quick": ["grok-2-latest"],
        "deep": ["grok-2-latest"],
    },
    "deepseek": {
        "quick": ["deepseek-chat"],
        "deep": ["deepseek-reasoner"],
    },
    "ollama": {
        "quick": ["ollama/qwen2.5:latest"],
        "deep": ["ollama/qwen2.5:72b"],
    },
}


def get_available_models(provider: str) -> dict[str, list[str]]:
    return MODEL_CATALOG.get(provider, {"quick": [], "deep": []})
