"""反思与记忆更新模块（辩论模式）"""
from agents.common.memory import FinancialSituationMemory
from agents.common.states import AgentState

_global_memory = FinancialSituationMemory()


def get_global_memory() -> FinancialSituationMemory:
    return _global_memory


def reflect_and_remember(
    state: AgentState,
    actual_return: float | None = None,
    memory: FinancialSituationMemory | None = None,
) -> None:
    """基于实际收益反馈，将当前分析情境存入 BM25 记忆

    Args:
        state: 当前 Agent 状态
        actual_return: 实际收益率（如 0.15 表示 +15%，-0.05 表示 -5%）
        memory: 情景记忆实例，默认使用全局实例
    """
    mem = memory if memory is not None else _global_memory
    ticker = state.get("ticker", "")
    trade_date = state.get("trade_date", "")
    final_decision = state.get("final_decision", {})
    debate_history = state.get("debate_history", [])

    key_points = []
    if state.get("market_report"):
        key_points.append(f"Market: {state['market_report'][:200]}")
    if state.get("fundamentals_report"):
        key_points.append(f"Fundamentals: {state['fundamentals_report'][:200]}")
    if debate_history:
        last_args = debate_history[-2:] if len(debate_history) >= 2 else debate_history
        key_points.append("Debate: " + " | ".join([e["argument"][:100] for e in last_args]))

    situation = f"{ticker} {trade_date}: {'; '.join(key_points)}"

    if actual_return is not None:
        outcome = f"Action: {final_decision.get('action', 'UNKNOWN')}, Return: {actual_return:+.1%}"
    else:
        outcome = f"Action: {final_decision.get('action', 'UNKNOWN')}, Return: pending"

    mem.add_situation(situation, outcome)
