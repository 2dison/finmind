"""研究经理 Agent（辩论模式），裁决多空辩论"""
import json
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def research_manager_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    debate_history = state.get("debate_history", [])

    debate_text = "\n\n".join([
        f"【第{e['round']}轮 {e['speaker'].upper()}】{e['argument']}"
        for e in debate_history
    ]) or "暂无辩论记录"

    prompt = f"""你是首席研究经理，请综合以下多空辩论，对 {ticker} 做出研究判断：

辩论记录：
{debate_text}

请客观评估多空双方论点的质量，给出你的判断：

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "基于辩论的综合判断"}}"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="research_manager",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="research_manager",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Research manager judgment failed: {e}",
        )

    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
