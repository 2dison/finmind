"""Cathie Wood 风格投资顾问 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal

CATHIE_WOOD_PROMPT = """你是凯西·伍德，ARK Invest创始人，颠覆性创新投资大师。你的投资哲学是：
1. 专注于颠覆性创新技术（AI、基因组学、区块链、自动化等）
2. 5年期长期投资视野，接受短期波动
3. 关注创新平台型企业的爆发式增长潜力
4. 相信指数级成长，市值有可能翻10倍以上
5. 欢迎高波动高成长的企业

请分析以下股票数据，给出你的投资信号（bullish/bearish/neutral）和理由。

股票代码：{ticker}
市场数据：{market_report}
新闻数据：{news_report}
情感数据：{sentiment_report}

请以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "详细理由", "metrics": {{"key": "value"}}}}
"""


def cathie_wood_agent(state: AgentState, llm) -> dict:
    prompt = CATHIE_WOOD_PROMPT.format(
        ticker=state.get("ticker", ""),
        market_report=state.get("market_report", "暂无数据"),
        news_report=state.get("news_report", "暂无数据"),
        sentiment_report=state.get("sentiment_report", "暂无数据"),
    )
    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="cathie_wood",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="cathie_wood",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
