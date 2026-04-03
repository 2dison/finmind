"""激进型风险顾问（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, DebateEntry


def aggressive_risk_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    final_decision = state.get("final_decision", {})
    risk_history = state.get("risk_debate_history", [])
    current_round = len([e for e in risk_history if e["speaker"] == "aggressive"]) + 1

    prompt = f"""你是激进型风险顾问，倾向于接受更高风险换取更高收益。

当前 {ticker} 的投资决策：{final_decision}

请从激进投资视角提出观点：为什么此时应该加大仓位？潜在收益是否足以覆盖风险？（150字以内）"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        argument = response.content.strip()
    except Exception as e:
        argument = f"Aggressive risk argument failed: {e}"

    entry = DebateEntry(round=current_round, speaker="aggressive", stance="bullish", argument=argument)
    history = list(risk_history)
    history.append(entry)
    return {"risk_debate_history": history}
