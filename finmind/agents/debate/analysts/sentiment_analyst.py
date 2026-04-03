"""情感分析师 Agent（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState


def sentiment_analyst_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    news = state.get("news_report", "")
    prompt = f"""你是专业情感分析师。请分析市场对 {ticker} 的情感倾向：

相关新闻：{news[:1000] if news else '暂无'}

请评估：
1. 散户投资者情绪（恐慌/贪婪指数）
2. 机构投资者态度
3. 分析师评级变化
4. 社交媒体热度和情感
5. 大宗交易异动

给出情感分析报告。"""
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        report = response.content
    except Exception as e:
        report = f"Sentiment analysis failed: {e}"
    return {"sentiment_report": report}
