"""辩论模式 StateGraph"""
from langgraph.graph import StateGraph, START, END
from finmind.agents.common.states import AgentState


def should_continue_debate(state: AgentState, max_rounds: int = 1) -> str:
    """判断是否继续辩论"""
    debate_history = state.get("debate_history", [])
    bull_rounds = len([e for e in debate_history if e["speaker"] == "bull"])
    if bull_rounds >= max_rounds:
        return "research_manager"
    return "bear_researcher"


def should_continue_risk(state: AgentState, max_rounds: int = 1) -> str:
    """判断是否继续风险辩论"""
    risk_history = state.get("risk_debate_history", [])
    if len(risk_history) >= max_rounds * 3:
        return "portfolio_manager"
    return "neutral_risk"


def build_debate_graph(
    llm_quick,
    llm_deep,
    max_debate_rounds: int = 1,
    max_risk_rounds: int = 1,
) -> StateGraph:
    """构建辩论模式的 LangGraph 图

    结构：
    START → [market_analyst, news_analyst, sentiment_analyst, fundamentals_analyst]
          → bull_researcher ↔ bear_researcher (max_debate_rounds 轮)
          → research_manager
          → [aggressive_risk, neutral_risk, conservative_risk]
          → portfolio_manager → END
    """
    from finmind.agents.debate.analysts.market_analyst import market_analyst_node
    from finmind.agents.debate.analysts.news_analyst import news_analyst_node
    from finmind.agents.debate.analysts.sentiment_analyst import sentiment_analyst_node
    from finmind.agents.debate.analysts.fundamentals_analyst import fundamentals_analyst_node
    from finmind.agents.debate.researchers.bull_researcher import bull_researcher_node
    from finmind.agents.debate.researchers.bear_researcher import bear_researcher_node
    from finmind.agents.debate.managers.research_manager import research_manager_node
    from finmind.agents.debate.managers.portfolio_manager import portfolio_manager_node
    from finmind.agents.debate.trader.trader import trader_node
    from finmind.agents.debate.risk.aggressive import aggressive_risk_node
    from finmind.agents.debate.risk.neutral import neutral_risk_node
    from finmind.agents.debate.risk.conservative import conservative_risk_node

    builder = StateGraph(AgentState)

    builder.add_node("market_analyst", lambda s: market_analyst_node(s, llm_quick))
    builder.add_node("news_analyst", lambda s: news_analyst_node(s, llm_quick))
    builder.add_node("sentiment_analyst", lambda s: sentiment_analyst_node(s, llm_quick))
    builder.add_node("fundamentals_analyst", lambda s: fundamentals_analyst_node(s, llm_quick))
    builder.add_node("bull_researcher", lambda s: bull_researcher_node(s, llm_deep))
    builder.add_node("bear_researcher", lambda s: bear_researcher_node(s, llm_deep))
    builder.add_node("research_manager", lambda s: research_manager_node(s, llm_deep))
    builder.add_node("trader", lambda s: trader_node(s, llm_quick))
    builder.add_node("aggressive_risk", lambda s: aggressive_risk_node(s, llm_quick))
    builder.add_node("neutral_risk", lambda s: neutral_risk_node(s, llm_quick))
    builder.add_node("conservative_risk", lambda s: conservative_risk_node(s, llm_quick))
    builder.add_node("portfolio_manager", lambda s: portfolio_manager_node(s, llm_deep))

    builder.add_edge(START, "market_analyst")
    builder.add_edge(START, "news_analyst")
    builder.add_edge(START, "fundamentals_analyst")
    builder.add_edge("market_analyst", "sentiment_analyst")
    builder.add_edge("news_analyst", "sentiment_analyst")
    builder.add_edge("fundamentals_analyst", "sentiment_analyst")
    builder.add_edge("sentiment_analyst", "bull_researcher")

    builder.add_conditional_edges(
        "bull_researcher",
        lambda s: should_continue_debate(s, max_debate_rounds),
        {"bear_researcher": "bear_researcher", "research_manager": "research_manager"},
    )
    builder.add_edge("bear_researcher", "bull_researcher")

    builder.add_edge("research_manager", "trader")
    builder.add_edge("trader", "aggressive_risk")
    builder.add_edge("trader", "neutral_risk")
    builder.add_edge("trader", "conservative_risk")
    builder.add_edge("aggressive_risk", "portfolio_manager")
    builder.add_edge("neutral_risk", "portfolio_manager")
    builder.add_edge("conservative_risk", "portfolio_manager")
    builder.add_edge("portfolio_manager", END)

    return builder.compile()
