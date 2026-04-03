"""基本面分析师 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def fundamentals_agent(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    fundamentals = state.get("fundamentals_report", "暂无数据")
    prompt = f"""你是一位专业的基本面分析师。请基于以下基本面数据，分析 {ticker} 的投资价值：

{fundamentals}

请评估：PE、PB、ROE、营收增长、净利润增长、资产负债率等关键指标。

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "分析理由", "metrics": {{"pe": "", "pb": "", "roe": ""}}}}"""

    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="fundamentals_analyst",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="fundamentals_analyst",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
