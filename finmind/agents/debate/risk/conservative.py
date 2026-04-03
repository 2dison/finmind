"""保守型风险顾问（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, DebateEntry


def conservative_risk_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    final_decision = state.get("final_decision", {})
    risk_history = state.get("risk_debate_history", [])
    current_round = len([e for e in risk_history if e["speaker"] == "conservative"]) + 1

    prompt = f"""你是保守型风险顾问，首要目标是保护本金。

当前 {ticker} 的投资决策：{final_decision}

请从保守视角提出观点：有哪些下行风险需要关注？应该如何控制仓位以防范最坏情况？（150字以内）"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        argument = response.content.strip()
    except Exception as e:
        argument = f"Conservative risk argument failed: {e}"

    entry = DebateEntry(round=current_round, speaker="conservative", stance="bearish", argument=argument)
    history = list(risk_history)
    history.append(entry)
    return {"risk_debate_history": history}
