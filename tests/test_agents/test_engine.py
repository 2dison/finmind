import pytest
import json
from unittest.mock import MagicMock, patch
from finmind.agents.engine import AnalysisEngine
from finmind.agents.common.states import AnalystSignal, FinalDecision


def make_fake_state_with_decision():
    signals = [
        AnalystSignal("warren_buffett", "bullish", 0.9, "Strong moat"),
        AnalystSignal("fundamentals_analyst", "bullish", 0.8, "Good ROE"),
    ]
    decision = FinalDecision(action="BUY", confidence=0.85, reasoning="Strong consensus", position_size=0.1)
    return {
        "analyst_signals": signals,
        "final_decision": decision,
        "debate_history": [],
        "risk_debate_history": [],
    }


def test_engine_init():
    engine = AnalysisEngine()
    assert engine is not None


def test_engine_with_mock_graph():
    engine = AnalysisEngine(config={"llm_provider": "openai", "quick_model": "gpt-4.1-mini", "deep_model": "gpt-4.1"})
    mock_graph = MagicMock()
    mock_graph.invoke.return_value = make_fake_state_with_decision()

    mock_factory = MagicMock()
    mock_factory.create_quick.return_value = MagicMock()
    mock_factory.create_deep.return_value = MagicMock()

    with patch("finmind.agents.engine.AnalysisEngine._get_llms", return_value=(MagicMock(), MagicMock())):
        with patch("finmind.agents.parallel.graph.build_parallel_graph", return_value=mock_graph):
            result = engine.analyze("600519", "2024-01-15", mode="parallel")

    assert result.final_decision["action"] in ("BUY", "HOLD", "SELL")
    assert result.ticker == "600519"
    assert result.trade_date == "2024-01-15"


def test_engine_returns_hold_on_llm_failure():
    engine = AnalysisEngine()
    with patch("finmind.agents.engine.AnalysisEngine._get_llms", side_effect=Exception("LLM failed")):
        result = engine.analyze("AAPL", "2024-01-15", mode="parallel")
    assert result.final_decision["action"] == "HOLD"
    assert result.ticker == "AAPL"
