"""统一分析引擎 - 双模式入口"""
import time
from datetime import datetime
from loguru import logger
from finmind.agents.common.states import AgentState, AnalysisResult
from finmind.agents.common.signal_aggregator import SignalAggregator


class AnalysisEngine:
    """统一分析引擎，支持并行模式和辩论式深度模式"""

    def __init__(self, config: dict | None = None):
        self._config = config or {}
        self._aggregator = SignalAggregator()
        self._llm_quick = None
        self._llm_deep = None

    def _get_llms(self):
        if self._llm_quick is None or self._llm_deep is None:
            from finmind.llm.langchain_client import LangChainClientFactory
            factory = LangChainClientFactory(
                provider=self._config.get("llm_provider", "openai"),
                quick_model=self._config.get("quick_model", "gpt-4.1-mini"),
                deep_model=self._config.get("deep_model", "gpt-4.1"),
            )
            self._llm_quick = factory.create_quick()
            self._llm_deep = factory.create_deep()
        return self._llm_quick, self._llm_deep

    def analyze(
        self,
        ticker: str,
        trade_date: str | None = None,
        mode: str = "parallel",
        selected_analysts: list[str] | None = None,
        config_overrides: dict | None = None,
    ) -> AnalysisResult:
        """执行股票分析

        Args:
            ticker: 股票代码，如 '600519'、'AAPL'
            trade_date: 分析日期，默认为今天
            mode: 'parallel'（并行名投顾）或 'debate'（辩论式深度）
            selected_analysts: 指定分析师列表（仅并行模式）
            config_overrides: 临时覆盖配置

        Returns:
            AnalysisResult 对象
        """
        if trade_date is None:
            trade_date = datetime.now().strftime("%Y-%m-%d")

        cfg = {**self._config, **(config_overrides or {})}
        from finmind.data.base import detect_market
        try:
            market = detect_market(ticker, cfg.get("market", "auto"))
        except ValueError:
            market = "CN"

        initial_state = AgentState(
            ticker=ticker,
            trade_date=trade_date,
            market=market,
            analyst_signals=[],
            debate_history=[],
            risk_debate_history=[],
        )

        start_time = time.time()
        logger.info(f"Starting {mode} analysis for {ticker} on {trade_date}")

        try:
            llm_quick, llm_deep = self._get_llms()
        except Exception as e:
            logger.error(f"Failed to initialize LLM clients: {e}")
            return self._empty_result(ticker, trade_date, market, mode, start_time, str(e))

        try:
            if mode == "parallel":
                from finmind.agents.parallel.graph import build_parallel_graph
                graph = build_parallel_graph(
                    llm_quick=llm_quick,
                    llm_deep=llm_deep,
                    selected_analysts=selected_analysts,
                )
            elif mode == "debate":
                from finmind.agents.debate.graph import build_debate_graph
                graph = build_debate_graph(
                    llm_quick=llm_quick,
                    llm_deep=llm_deep,
                    max_debate_rounds=cfg.get("max_debate_rounds", 1),
                    max_risk_rounds=cfg.get("max_risk_rounds", 1),
                )
            else:
                raise ValueError(f"Unknown mode: {mode}. Use 'parallel' or 'debate'.")

            final_state = graph.invoke(initial_state)
            elapsed = time.time() - start_time

            signals = final_state.get("analyst_signals", [])
            decision = final_state.get("final_decision")

            if decision is None:
                decision = self._aggregator.aggregate(signals)

            report = self._generate_report(ticker, trade_date, mode, signals, decision, cfg)

            result = AnalysisResult(
                ticker=ticker,
                trade_date=trade_date,
                market=market,
                mode=mode,
                analyst_signals=signals,
                final_decision=decision,
                report_markdown=report,
                elapsed_seconds=elapsed,
            )
            logger.info(f"Analysis completed for {ticker}: {decision['action']} in {elapsed:.1f}s")
            return result

        except Exception as e:
            logger.error(f"Analysis failed for {ticker}: {e}")
            return self._empty_result(ticker, trade_date, market, mode, start_time, str(e))

    def reflect(self, ticker: str, actual_return: float, state: AgentState | None = None) -> None:
        """基于实际收益更新 BM25 记忆"""
        from finmind.agents.debate.reflection import reflect_and_remember
        if state is None:
            state = AgentState(ticker=ticker, trade_date=datetime.now().strftime("%Y-%m-%d"))
        reflect_and_remember(state, actual_return=actual_return)

    def _generate_report(
        self, ticker: str, trade_date: str, mode: str,
        signals: list, decision: dict, cfg: dict,
    ) -> str:
        lang = cfg.get("output_language", "Chinese")
        if lang == "Chinese":
            lines = [
                f"# {ticker} 投资分析报告",
                f"**分析日期：** {trade_date}  |  **分析模式：** {'并行名投顾' if mode == 'parallel' else '辩论式深度'}",
                "",
                "## 分析师信号",
            ]
            for s in signals:
                emoji = "🟢" if s.direction == "bullish" else "🔴" if s.direction == "bearish" else "🟡"
                lines.append(f"- {emoji} **{s.analyst_name}**: {s.direction} (置信度 {s.confidence:.0%})")
                lines.append(f"  > {s.reasoning[:150]}")
            lines += [
                "",
                "## 最终决策",
                f"**操作建议：** {decision['action']}",
                f"**置信度：** {decision.get('confidence', 0):.0%}",
                f"**建议仓位：** {decision.get('position_size', 0):.1%}",
                f"**决策理由：** {decision.get('reasoning', '')}",
            ]
        else:
            lines = [
                f"# {ticker} Investment Analysis Report",
                f"**Date:** {trade_date}  |  **Mode:** {mode}",
                "",
                "## Analyst Signals",
            ]
            for s in signals:
                lines.append(f"- **{s.analyst_name}**: {s.direction} ({s.confidence:.0%})")
                lines.append(f"  > {s.reasoning[:150]}")
            lines += [
                "",
                "## Final Decision",
                f"**Action:** {decision['action']}",
                f"**Confidence:** {decision.get('confidence', 0):.0%}",
                f"**Position Size:** {decision.get('position_size', 0):.1%}",
                f"**Reasoning:** {decision.get('reasoning', '')}",
            ]
        return "\n".join(lines)

    def _empty_result(
        self, ticker: str, trade_date: str, market: str,
        mode: str, start_time: float, error_msg: str,
    ) -> AnalysisResult:
        from finmind.agents.common.states import FinalDecision
        decision = FinalDecision(action="HOLD", confidence=0.0, reasoning=error_msg, position_size=0.0)
        return AnalysisResult(
            ticker=ticker,
            trade_date=trade_date,
            market=market,
            mode=mode,
            analyst_signals=[],
            final_decision=decision,
            report_markdown=f"# {ticker} Analysis Failed\n\nError: {error_msg}",
            elapsed_seconds=time.time() - start_time,
        )
