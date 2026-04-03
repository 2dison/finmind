"""中立型风险顾问（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, DebateEntry


def neutral_risk_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    final_decision = state.get("final_decision", {})
    risk_history = state.get("risk_debate_history", [])
    current_round = len([e for e in risk_history if e["speaker"] == "neutral_risk"]) + 1

    prompt = f"""你是中立型风险顾问，寻求风险收益平衡。

当前 {ticker} 的投资决策：{final_decision}

请从平衡角度提出观点：如何在控制风险的前提下获取合理收益？（150字以内）"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        argument = response.content.strip()
    except Exception as e:
        argument = f"Neutral risk argument failed: {e}"

    entry = DebateEntry(round=current_round, speaker="neutral_risk", stance="neutral", argument=argument)
    history = list(risk_history)
    history.append(entry)
    return {"risk_debate_history": history}
