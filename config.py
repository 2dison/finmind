# finmind/config.py
import os
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

DEFAULT_CONFIG = {
    "project_name": "FinMind",
    "results_dir": "./results",
    "data_cache_dir": "./cache",
    "llm_provider": "openai",
    "quick_model": "gpt-5.4-mini",
    "deep_model": "gpt-5.4",
    "google_thinking_level": None,
    "openai_reasoning_effort": None,
    "anthropic_effort": None,
    "litellm_model": "gpt-5.4-mini",
    "litellm_fallback_models": [],
    "litellm_api_keys": {},
    "default_analysis_mode": "parallel",
    "max_debate_rounds": 1,
    "max_risk_rounds": 1,
    "selected_analysts": [],
    "output_language": "Chinese",
    "data_vendors": {
        # 默认仅启用当前已实现并经过测试的数据源。
        # tushare/baostock/pytdx/longbridge 为后续扩展项，可按需接入。
        "CN": ["efinance", "akshare"],
        "HK": ["yfinance", "akshare"],
        "US": ["yfinance"],
    },
    "schedule_enabled": False,
    "schedule_times": {
        "CN": "15:30",
        "HK": "16:30",
        "US": "05:30",
    },
    "notification_channels": [
        "wecom", "feishu", "telegram", "discord",
        "email", "dingtalk", "webhook",
    ],
    "database_url": "sqlite:///finmind.db",
    "backtest_enabled": False,
}

_ENV_TO_CONFIG = {
    "LLM_PROVIDER": ("llm_provider", str),
    "QUICK_MODEL": ("quick_model", str),
    "DEEP_MODEL": ("deep_model", str),
    "LITELLM_MODEL": ("litellm_model", str),
    "DEFAULT_ANALYSIS_MODE": ("default_analysis_mode", str),
    "DATABASE_URL": ("database_url", str),
    "SCHEDULE_ENABLED": ("schedule_enabled", lambda v: v.lower() in ("true", "1")),
    "LOG_LEVEL": ("log_level", str),
    "MAX_WORKERS": ("max_workers", int),
    "OUTPUT_LANGUAGE": ("output_language", str),
}


def get_config() -> dict:
    config = DEFAULT_CONFIG.copy()
    for env_key, (config_key, converter) in _ENV_TO_CONFIG.items():
        val = os.getenv(env_key)
        if val is not None:
            try:
                config[config_key] = converter(val)
            except (ValueError, TypeError):
                logger.warning(f"Invalid value for {env_key}: {val}")
    return config


def reload_config() -> dict:
    load_dotenv(override=True)
    return get_config()
