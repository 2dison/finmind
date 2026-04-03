from finmind.agents.common.states import AnalystSignal, FinalDecision

DIRECTION_SCORE = {"bullish": 1.0, "neutral": 0.0, "bearish": -1.0}


class SignalAggregator:
    def aggregate(
        self,
        signals: list[AnalystSignal],
        strategy: str = "confidence_weighted",
    ) -> FinalDecision:
        if not signals:
            return FinalDecision(action="HOLD", confidence=0.0, reasoning="No signals", position_size=0.0)

        method = {
            "confidence_weighted": self._confidence_weighted,
            "majority_vote": self._majority_vote,
            "conservative": self._conservative,
        }.get(strategy, self._confidence_weighted)

        return method(signals)

    def _confidence_weighted(self, signals: list[AnalystSignal]) -> FinalDecision:
        total_weight = sum(s.confidence for s in signals)
        if total_weight == 0:
            return FinalDecision(action="HOLD", confidence=0.0, reasoning="Zero total confidence", position_size=0.0)

        weighted_score = sum(DIRECTION_SCORE[s.direction] * s.confidence for s in signals) / total_weight
        action = "BUY" if weighted_score > 0.2 else ("SELL" if weighted_score < -0.2 else "HOLD")
        confidence = abs(weighted_score)
        reasons = [f"{s.analyst_name}: {s.direction} ({s.confidence:.0%})" for s in signals]

        return FinalDecision(
            action=action, confidence=round(confidence, 3),
            reasoning="; ".join(reasons), position_size=round(confidence * 0.1, 3),
        )

    def _majority_vote(self, signals: list[AnalystSignal]) -> FinalDecision:
        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        for s in signals:
            counts[s.direction] += 1
        dominant = max(counts, key=counts.get)
        total = len(signals)
        ratio = counts[dominant] / total

        if dominant == "bullish" and ratio > 0.5:
            action = "BUY"
        elif dominant == "bearish" and ratio > 0.5:
            action = "SELL"
        else:
            action = "HOLD"

        return FinalDecision(
            action=action, confidence=round(ratio, 3),
            reasoning=f"Majority {dominant} ({counts[dominant]}/{total})",
            position_size=round(ratio * 0.1, 3),
        )

    def _conservative(self, signals: list[AnalystSignal]) -> FinalDecision:
        counts = {"bullish": 0, "bearish": 0, "neutral": 0}
        for s in signals:
            counts[s.direction] += 1
        total = len(signals)

        for direction in ("bullish", "bearish"):
            if counts[direction] / total >= 0.7:
                action = "BUY" if direction == "bullish" else "SELL"
                return FinalDecision(
                    action=action, confidence=round(counts[direction] / total, 3),
                    reasoning=f"Strong consensus {direction} ({counts[direction]}/{total})",
                    position_size=0.05,
                )

        return FinalDecision(action="HOLD", confidence=0.3, reasoning="No strong consensus", position_size=0.0)
