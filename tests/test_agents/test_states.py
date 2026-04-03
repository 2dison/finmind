from finmind.agents.common.states import AnalystSignal, FinalDecision, DebateEntry


def test_analyst_signal_creation():
    signal = AnalystSignal(
        analyst_name="warren_buffett",
        direction="bullish",
        confidence=0.85,
        reasoning="Strong moat and consistent earnings",
        metrics={"roe": 0.25, "pe_ratio": 30.5},
    )
    assert signal.direction == "bullish"
    assert 0 <= signal.confidence <= 1


def test_final_decision_fields():
    decision = FinalDecision(
        action="BUY", confidence=0.8,
        reasoning="Consensus bullish", position_size=0.1,
    )
    assert decision["action"] == "BUY"


def test_debate_entry_fields():
    entry = DebateEntry(round=1, speaker="bull", stance="bullish", argument="Revenue growth 20%")
    assert entry["round"] == 1
