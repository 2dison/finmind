"""新闻分析师 Agent（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState


def news_analyst_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    prompt = f"""你是专业新闻分析师。请分析 {ticker} 的最新新闻动态：
1. 公司重大公告（增发、并购、业绩预告等）
2. 行业政策和监管变化
3. 竞争对手动态
4. 宏观经济环境影响
5. 主要风险事件

请给出详尽的新闻事件分析。"""
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        report = response.content
    except Exception as e:
        report = f"News analysis failed: {e}"
    return {"news_report": report}
