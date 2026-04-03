"""投资组合经理 Agent（并行模式的最终决策节点）"""
import json
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, FinalDecision
from finmind.agents.common.signal_aggregator import SignalAggregator


def portfolio_manager_agent(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    signals = state.get("analyst_signals", [])
    aggregator = SignalAggregator()
    preliminary = aggregator.aggregate(signals, strategy="confidence_weighted")

    signals_summary = "\n".join(
        [f"- {s.analyst_name}: {s.direction} (confidence: {s.confidence:.0%})\n  理由: {s.reasoning[:100]}..."
         for s in signals]
        if signals else ["- 暂无信号"]
    )

    prompt = f"""你是首席投资组合经理，请综合以下分析师意见，为 {ticker} 做出最终投资决策：

{signals_summary}

初步量化聚合结果：{preliminary["action"]} (置信度: {preliminary["confidence"]:.0%})

请给出最终建议（BUY/HOLD/SELL），并说明仓位大小（position_size: 0.0-0.2）。

以JSON格式输出：
{{"action": "BUY/HOLD/SELL", "confidence": 0.0-1.0, "reasoning": "综合决策理由", "position_size": 0.0-0.2}}"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        decision = FinalDecision(
            action=data.get("action", preliminary["action"]),
            confidence=float(data.get("confidence", preliminary["confidence"])),
            reasoning=data.get("reasoning", preliminary["reasoning"]),
            position_size=float(data.get("position_size", preliminary["position_size"])),
        )
    except Exception as e:
        decision = preliminary

    return {"final_decision": decision}
