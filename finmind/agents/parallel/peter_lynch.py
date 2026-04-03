"""Peter Lynch 风格投资顾问 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal

PETER_LYNCH_PROMPT = """你是彼得·林奇，麦哲伦基金传奇基金经理。你的投资哲学是：
1. 投资你了解的行业和公司（Buy what you know）
2. 寻找PEG比率低的成长股
3. 关注每股盈利增长率和资产负债表健康状况
4. 避免"天花板"行业，寻找未被机构发现的潜力股
5. 关注内部人购股行为

请分析以下股票数据，给出你的投资信号（bullish/bearish/neutral）和理由。

股票代码：{ticker}
市场数据：{market_report}
基本面数据：{fundamentals_report}
情感数据：{sentiment_report}

请以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "详细理由", "metrics": {{"key": "value"}}}}
"""


def peter_lynch_agent(state: AgentState, llm) -> dict:
    prompt = PETER_LYNCH_PROMPT.format(
        ticker=state.get("ticker", ""),
        market_report=state.get("market_report", "暂无数据"),
        fundamentals_report=state.get("fundamentals_report", "暂无数据"),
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
            analyst_name="peter_lynch",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="peter_lynch",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
