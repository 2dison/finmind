"""投资组合经理 Agent（辩论模式的最终决策节点）"""
import json
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, FinalDecision
from finmind.agents.common.signal_aggregator import SignalAggregator


def portfolio_manager_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    signals = state.get("analyst_signals", [])
    debate_history = state.get("debate_history", [])
    risk_debate = state.get("risk_debate_history", [])

    aggregator = SignalAggregator()
    preliminary = aggregator.aggregate(signals, strategy="conservative")

    debate_summary = "\n".join([
        f"【{e['speaker'].upper()}】{e['argument'][:100]}..."
        for e in (debate_history + risk_debate)
    ]) or "暂无辩论记录"

    signals_summary = "\n".join([
        f"- {s.analyst_name}: {s.direction} ({s.confidence:.0%})"
        for s in signals
    ]) or "暂无信号"

    prompt = f"""你是首席投资组合经理，做出 {ticker} 的最终投资决策：

分析师信号：
{signals_summary}

辩论摘要：
{debate_summary}

初步量化结果：{preliminary["action"]} (置信度: {preliminary["confidence"]:.0%})

请给出最终决策（BUY/HOLD/SELL）和仓位大小（0.0-0.2）：

以JSON格式输出：
{{"action": "BUY/HOLD/SELL", "confidence": 0.0-1.0, "reasoning": "综合判断", "position_size": 0.0-0.2}}"""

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
