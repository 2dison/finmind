"""技术分析师 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def technicals_agent(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    market_data = state.get("market_report", "暂无数据")
    prompt = f"""你是一位专业的技术分析师。请基于以下市场数据，对 {ticker} 进行技术分析：

{market_data}

请评估：趋势方向、支撑/阻力位、均线系统、量价关系、RSI/MACD等技术指标。

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "技术分析理由", "metrics": {{"trend": "", "support": "", "resistance": ""}}}}"""

    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="technicals_analyst",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="technicals_analyst",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
