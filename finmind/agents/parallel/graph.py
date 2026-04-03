"""并行模式名投顾 StateGraph"""
from langgraph.graph import StateGraph, START, END
from finmind.agents.common.states import AgentState

AVAILABLE_ANALYSTS = [
    "warren_buffett",
    "charlie_munger",
    "peter_lynch",
    "cathie_wood",
    "fundamentals",
    "technicals",
    "sentiment",
]


def build_parallel_graph(
    llm_quick,
    llm_deep,
    selected_analysts: list[str] | None = None,
) -> StateGraph:
    """构建名投顾并行模式的 LangGraph 图

    并行节点结构：
    START → [analyst_1, analyst_2, ..., analyst_n] → risk_manager → portfolio_manager → END
    """
    from finmind.agents.parallel.warren_buffett import warren_buffett_agent
    from finmind.agents.parallel.charlie_munger import charlie_munger_agent
    from finmind.agents.parallel.peter_lynch import peter_lynch_agent
    from finmind.agents.parallel.cathie_wood import cathie_wood_agent
    from finmind.agents.parallel.fundamentals import fundamentals_agent
    from finmind.agents.parallel.technicals import technicals_agent
    from finmind.agents.parallel.sentiment import sentiment_agent
    from finmind.agents.parallel.risk_manager import risk_manager_agent
    from finmind.agents.parallel.portfolio_manager import portfolio_manager_agent

    analysts_to_use = selected_analysts or AVAILABLE_ANALYSTS

    agent_map = {
        "warren_buffett": lambda s: warren_buffett_agent(s, llm_deep),
        "charlie_munger": lambda s: charlie_munger_agent(s, llm_deep),
        "peter_lynch": lambda s: peter_lynch_agent(s, llm_quick),
        "cathie_wood": lambda s: cathie_wood_agent(s, llm_quick),
        "fundamentals": lambda s: fundamentals_agent(s, llm_quick),
        "technicals": lambda s: technicals_agent(s, llm_quick),
        "sentiment": lambda s: sentiment_agent(s, llm_quick),
    }

    builder = StateGraph(AgentState)

    active_agents = []
    for name in analysts_to_use:
        if name in agent_map:
            node_name = f"analyst_{name}"
            builder.add_node(node_name, agent_map[name])
            active_agents.append(node_name)

    builder.add_node("risk_manager", lambda s: risk_manager_agent(s, llm_quick))
    builder.add_node("portfolio_manager", lambda s: portfolio_manager_agent(s, llm_deep))

    for node_name in active_agents:
        builder.add_edge(START, node_name)
        builder.add_edge(node_name, "risk_manager")

    builder.add_edge("risk_manager", "portfolio_manager")
    builder.add_edge("portfolio_manager", END)

    return builder.compile()
