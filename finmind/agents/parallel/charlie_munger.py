"""Charlie Munger 风格投资顾问 Agent"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState, AnalystSignal

CHARLIE_MUNGER_PROMPT = """你是查理·芒格，理性主义和多元思维模型投资大师。你的投资哲学是：
1. 使用多学科思维模型评估企业
2. 寻找具有强大竞争优势和高质量管理层的企业
3. 关注企业的定价权和资本回报率
4. 避免被认知偏见影响决策
5. 反向思考：先考虑什么会让投资失败

请分析以下股票数据，给出你的投资信号（bullish/bearish/neutral）和理由。

股票代码：{ticker}
市场数据：{market_report}
基本面数据：{fundamentals_report}

请以JSON格式输出：
{{"direction": "bullish/bearish/neutral", "confidence": 0.0-1.0, "reasoning": "详细理由", "metrics": {{"key": "value"}}}}
"""


def charlie_munger_agent(state: AgentState, llm) -> dict:
    prompt = CHARLIE_MUNGER_PROMPT.format(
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
        data = json.loads(content)
        signal = AnalystSignal(
            analyst_name="charlie_munger",
            direction=data.get("direction", "neutral"),
            confidence=float(data.get("confidence", 0.5)),
            reasoning=data.get("reasoning", ""),
            metrics=data.get("metrics", {}),
        )
    except Exception as e:
        signal = AnalystSignal(
            analyst_name="charlie_munger",
            direction="neutral",
            confidence=0.3,
            reasoning=f"Analysis failed: {e}",
        )
    signals = list(state.get("analyst_signals", []))
    signals.append(signal)
    return {"analyst_signals": signals}
