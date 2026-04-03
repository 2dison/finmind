from finmind.agents.common.states import AnalystSignal
from finmind.agents.common.signal_aggregator import SignalAggregator


def _make_signal(name, direction, confidence):
    return AnalystSignal(
        analyst_name=name, direction=direction,
        confidence=confidence, reasoning="test", metrics={},
    )


def test_confidence_weighted_bullish():
    signals = [
        _make_signal("a", "bullish", 0.9),
        _make_signal("b", "bullish", 0.7),
        _make_signal("c", "bearish", 0.3),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="confidence_weighted")
    assert decision["action"] == "BUY"
    assert decision["confidence"] > 0.5


def test_majority_vote_hold():
    signals = [
        _make_signal("a", "bullish", 0.6),
        _make_signal("b", "neutral", 0.5),
        _make_signal("c", "bearish", 0.5),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="majority_vote")
    assert decision["action"] == "HOLD"


def test_conservative_requires_strong_consensus():
    signals = [
        _make_signal("a", "bullish", 0.9),
        _make_signal("b", "bullish", 0.8),
        _make_signal("c", "neutral", 0.4),
    ]
    agg = SignalAggregator()
    decision = agg.aggregate(signals, strategy="conservative")
    assert decision["action"] in ("BUY", "HOLD")


def test_empty_signals_returns_hold():
    agg = SignalAggregator()
    decision = agg.aggregate([], strategy="confidence_weighted")
    assert decision["action"] == "HOLD"
