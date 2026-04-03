"""基本面分析师 Agent（辩论模式）"""
from langchain_core.messages import HumanMessage
from finmind.agents.common.states import AgentState


def fundamentals_analyst_node(state: AgentState, llm) -> dict:
    ticker = state.get("ticker", "")
    prompt = f"""你是专业基本面分析师。请对 {ticker} 进行深度基本面分析：
1. 财务质量（利润率、ROE、ROA、ROIC）
2. 成长性（营收增速、利润增速、新业务扩张）
3. 估值水平（PE/PB/PS/EV/EBITDA）
4. 资产负债结构（负债率、流动比率、利息覆盖率）
5. 现金流分析（经营/投资/融资现金流）
6. 行业竞争地位

请给出详细的基本面分析报告。"""
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        report = response.content
    except Exception as e:
        report = f"Fundamentals analysis failed: {e}"
    return {"fundamentals_report": report}
