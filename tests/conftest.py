# tests/conftest.py
import os
import pytest


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """确保测试间环境变量隔离"""
    for key in ["LLM_PROVIDER", "QUICK_MODEL", "DEEP_MODEL", "LITELLM_MODEL",
                "DEFAULT_ANALYSIS_MODE", "DATABASE_URL", "SCHEDULE_ENABLED",
                "LOG_LEVEL", "MAX_WORKERS", "OUTPUT_LANGUAGE"]:
        monkeypatch.delenv(key, raising=False)
