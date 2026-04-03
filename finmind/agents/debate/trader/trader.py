"""交易员 Agent（辩论模式）"""
import json
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def trader_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    final_decision = state.get("final_decision", {})
    debate_history = state.get("debate_history", [])

    prompt = f"""你是专业交易员，负责执行 {ticker} 的交易决策。

投资组合经理决策：{final_decision}
辩论背景：{len(debate_history)} 轮辩论

请评估交易时机和执行方式：
1. 是否适合当前市场流动性
2. 建议的进场策略（一次性/分批）
3. 止损位和止盈目标
4. 最优执行时间窗口

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "交易执行策略", "metrics": {{"stop_loss": "", "take_profit": "", "entry_strategy": ""}}}}"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="trader",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="trader",
            direction="neutral",
            confidence=0.5,
            reasoning=f"Trader node failed: {e}",
        )

    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
