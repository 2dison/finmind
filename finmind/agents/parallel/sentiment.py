"""情感分析师 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal


def sentiment_agent(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    news = state.get("news_report", "暂无新闻")
    sentiment = state.get("sentiment_report", "暂无情感数据")
    prompt = f"""你是一位专业的市场情感分析师。请基于以下新闻和情感数据，分析 {ticker} 的市场情感：

新闻数据：{news}

情感数据：{sentiment}

请评估：市场情绪（乐观/悲观/中性）、媒体报道倾向、机构态度等。

以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "情感分析理由", "metrics": {{"sentiment_score": "", "news_tone": ""}}}}"""

    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="sentiment_analyst",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="sentiment_analyst",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
