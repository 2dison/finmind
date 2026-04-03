"""市场分析师 Agent（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState


def market_analyst_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    prompt = f"""你是专业市场分析师。请对 {ticker} 进行全面的市场走势分析：
1. K线形态分析（趋势、形态）
2. 成交量分析
3. 均线系统分析（MA5/10/20/60）
4. 技术指标（RSI/MACD/布林带）
5. 支撑位和阻力位

请给出详尽的市场分析报告。"""
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        report = response.content
    except Exception as e:
        report = f"Market analysis failed: {e}"
    return {"market_report": report}
