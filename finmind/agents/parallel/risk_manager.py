"""风险管理师 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def risk_manager_agent(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    signals = state.get("analyst_signals", [])
    fundamentals = state.get("fundamentals_report", "暂无数据")

    signals_summary = "\n".join(
        [f"- {s.analyst_name}: {s.direction} (confidence: {s.confidence:.0%})" for s in signals]
        if signals else ["- 暂无分析师信号"]
    )

    prompt = f"""你是一位专业的风险管理师。请基于以下信息，评估 {ticker} 的投资风险：

已有分析师信号：
{signals_summary}

基本面数据：{fundamentals}

请从风险角度评估：下行风险、流动性风险、行业/系统性风险、资产负债风险等。

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "风险评估理由", "metrics": {{"max_loss": "", "risk_level": "low/medium/high"}}}}"""

    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="risk_manager",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="risk_manager",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    existing_signals = list(state.get("analyst_signals", []))
    existing_signals.append(signal)
    return {"analyst_signals": existing_signals}
