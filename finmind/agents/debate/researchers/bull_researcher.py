"""多头研究员 Agent（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, DebateEntry


def bull_researcher_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    market_report = state.get("market_report", "")
    fundamentals = state.get("fundamentals_report", "")
    news = state.get("news_report", "")
    debate_history = state.get("debate_history", [])
    current_round = len([e for e in debate_history if e["speaker"] == "bull"]) + 1

    bear_args = "\n".join([
        f"- {e['argument'][:200]}" for e in debate_history if e["speaker"] == "bear"
    ]) or "（首轮辩论，空方尚未发言）"

    prompt = f"""你是一位激进的多头研究员，正在第 {current_round} 轮辩论中为 {ticker} 的买入观点辩护。

市场分析：{market_report[:500] if market_report else '暂无'}
基本面：{fundamentals[:500] if fundamentals else '暂无'}
新闻：{news[:300] if news else '暂无'}

空方论点：{bear_args}

请提出强有力的多头论点，反驳空方观点，说明为何应该买入 {ticker}。
直接给出你的论点（200字以内）。"""

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        argument = response.content.strip()
    except Exception as e:
        argument = f"Bull argument failed: {e}"

    entry = DebateEntry(round=current_round, speaker="bull", stance="bullish", argument=argument)
    history = list(debate_history)
    history.append(entry)
    return {"debate_history": history}
