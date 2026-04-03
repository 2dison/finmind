import pytest
from unittest.mock import MagicMock, patch
from finmind.agents.common.states import AgentState, AnalystSignal


def make_fake_llm(direction="bullish", confidence=0.8):
    """创建返回固定 JSON 的假 LLM"""
    import json
    fake_response = MagicMock()
    fake_response.content = json.dumps({
        "direction": direction,
        "confidence": confidence,
        "reasoning": "Test reasoning",
        "metrics": {},
        "action": "BUY",
        "position_size": 0.1,
    })
    llm = MagicMock()
    llm.invoke.return_value = fake_response
    return llm


def test_warren_buffett_agent_returns_signal():
    from finmind.agents.parallel.warren_buffett import warren_buffett_agent
    llm = make_fake_llm("bullish", 0.85)
    state = AgentState(ticker="600519", trade_date="2024-01-15", market="CN")
    result = warren_buffett_agent(state, llm)
    assert "analyst_signals" in result
    assert len(result["analyst_signals"]) == 1
    assert result["analyst_signals"][0].analyst_name == "warren_buffett"


def test_portfolio_manager_produces_final_decision():
    from finmind.agents.parallel.portfolio_manager import portfolio_manager_agent
    llm = make_fake_llm("bullish", 0.9)
    signals = [
        AnalystSignal("warren_buffett", "bullish", 0.9, "Strong moat"),
        AnalystSignal("fundamentals_analyst", "bullish", 0.8, "Good financials"),
    ]
    state = AgentState(
        ticker="600519",
        trade_date="2024-01-15",
        market="CN",
        analyst_signals=signals,
    )
    result = portfolio_manager_agent(state, llm)
    assert "final_decision" in result
    assert result["final_decision"]["action"] in ("BUY", "HOLD", "SELL")
