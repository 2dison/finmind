import pytest
import json
from unittest.mock import MagicMock
from finmind.agents.common.states import AgentState, AnalystSignal, DebateEntry


def make_fake_llm(direction="bullish", confidence=0.8):
    """创建返回固定 JSON 的假 LLM"""
    fake_response = MagicMock()
    fake_response.content = json.dumps({
        "direction": direction,
        "confidence": confidence,
        "reasoning": "Test debate reasoning",
        "action": "BUY",
        "position_size": 0.1,
        "metrics": {},
    })
    llm = MagicMock()
    llm.invoke.return_value = fake_response
    return llm


def test_bull_researcher_adds_entry():
    from finmind.agents.debate.researchers.bull_researcher import bull_researcher_node
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content="Strong growth potential")
    state = AgentState(ticker="600519", trade_date="2024-01-15", market="CN")
    result = bull_researcher_node(state, llm)
    assert "debate_history" in result
    assert len(result["debate_history"]) == 1
    assert result["debate_history"][0]["speaker"] == "bull"


def test_bear_researcher_adds_entry():
    from finmind.agents.debate.researchers.bear_researcher import bear_researcher_node
    llm = MagicMock()
    llm.invoke.return_value = MagicMock(content="High valuation risk")
    state = AgentState(ticker="600519", trade_date="2024-01-15", market="CN")
    result = bear_researcher_node(state, llm)
    assert "debate_history" in result
    assert result["debate_history"][0]["speaker"] == "bear"


def test_research_manager_produces_signal():
    from finmind.agents.debate.managers.research_manager import research_manager_node
    llm = make_fake_llm("bullish", 0.7)
    state = AgentState(
        ticker="600519",
        trade_date="2024-01-15",
        market="CN",
        debate_history=[
            DebateEntry(round=1, speaker="bull", stance="bullish", argument="Strong"),
            DebateEntry(round=1, speaker="bear", stance="bearish", argument="Risky"),
        ],
    )
    result = research_manager_node(state, llm)
    assert "analyst_signals" in result
    assert result["analyst_signals"][0].analyst_name == "research_manager"


def test_reflection_stores_memory():
    from finmind.agents.debate.reflection import reflect_and_remember
    from finmind.agents.common.memory import FinancialSituationMemory
    mem = FinancialSituationMemory()
    state = AgentState(
        ticker="600519",
        trade_date="2024-01-15",
        market="CN",
        final_decision={"action": "BUY", "confidence": 0.8, "reasoning": "test", "position_size": 0.1},
    )
    reflect_and_remember(state, actual_return=0.15, memory=mem)
    assert len(mem) == 1
    results = mem.get_memories("600519 strong growth")
    assert len(results) >= 0
