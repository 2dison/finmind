"""Warren Buffett 风格投资顾问 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal

WARREN_BUFFETT_PROMPT = """你是沃伦·巴菲特，传奇价值投资大师。你的投资哲学是：
1. 寻找具有持久竞争优势（护城河）的企业
2. 以合理价格买入优质企业
3. 关注企业长期盈利能力、ROE、自由现金流
4. 避免复杂难以理解的业务

请分析以下股票数据，给出你的投资信号（bullish/bearish/neutral）和理由。

股票代码：{ticker}
市场数据：{market_report}
基本面数据：{fundamentals_report}

请以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "详细理由", "metrics": {{"key": "value"}}}}
"""


def warren_buffett_agent(state: AgentState, llm) -> dict:
    prompt = WARREN_BUFFETT_PROMPT.format(
        ticker=state.get("ticker", ""),
        market_report=state.get("market_report", "暂无数据"),
        fundamentals_report=state.get("fundamentals_report", "暂无数据"),
    )
    try:
        import json
        response = llm.invoke([HumanMessage(content=prompt)])
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="warren_buffett",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="warren_buffett",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
