# tests/test_config.py
from config import get_config, DEFAULT_CONFIG


def test_default_config_has_required_keys():
    required = [
        "llm_provider", "quick_model", "deep_model",
        "default_analysis_mode", "data_vendors", "database_url",
    ]
    for key in required:
        assert key in DEFAULT_CONFIG, f"Missing key: {key}"


def test_get_config_returns_defaults():
    config = get_config()
    assert config["llm_provider"] == "openai"
    assert config["default_analysis_mode"] == "parallel"


def test_env_overrides_default(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    config = get_config()
    assert config["llm_provider"] == "anthropic"


def test_data_vendors_cn_has_entries():
    config = get_config()
    assert len(config["data_vendors"]["CN"]) >= 2
    assert "efinance" in config["data_vendors"]["CN"]
    assert "akshare" in config["data_vendors"]["CN"]

