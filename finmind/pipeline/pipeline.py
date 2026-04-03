"""分析流水线 - 批量分析 + 并发控制 + 错误隔离"""
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from loguru import logger
from finmind.agents.common.states import AnalysisResult, MarketReviewResult
from finmind.agents.engine import AnalysisEngine
from finmind.notification.dispatcher import NotificationDispatcher


def _build_dispatcher() -> NotificationDispatcher:
    """根据环境变量构建推送 Dispatcher"""
    from finmind.notification.channels.wecom import WecomChannel
    from finmind.notification.channels.feishu import FeishuChannel
    from finmind.notification.channels.telegram import TelegramChannel
    from finmind.notification.channels.discord import DiscordChannel
    from finmind.notification.channels.email_channel import EmailChannel
    from finmind.notification.channels.dingtalk import DingtalkChannel
    from finmind.notification.channels.webhook import WebhookChannel

    dispatcher = NotificationDispatcher()
    dispatcher.register_channel("wecom", WecomChannel())
    dispatcher.register_channel("feishu", FeishuChannel())
    dispatcher.register_channel("telegram", TelegramChannel())
    dispatcher.register_channel("discord", DiscordChannel())
    dispatcher.register_channel("email", EmailChannel())
    dispatcher.register_channel("dingtalk", DingtalkChannel())
    dispatcher.register_channel("webhook", WebhookChannel())
    return dispatcher


class AnalysisPipeline:
    """股票分析流水线

    支持：
    - 批量多股票分析（并发控制）
    - 错误隔离（单只股票失败不影响其他）
    - 分析完成后多渠道推送
    - 历史结果持久化
    """

    def __init__(self, config: dict | None = None):
        self._config = config or {}
        self._engine = AnalysisEngine(config=self._config)
        self._dispatcher: NotificationDispatcher | None = None
        self._max_workers = int(os.getenv("MAX_WORKERS", self._config.get("max_workers", 3)))

    @property
    def dispatcher(self) -> NotificationDispatcher:
        if self._dispatcher is None:
            self._dispatcher = _build_dispatcher()
        return self._dispatcher

    def run(
        self,
        tickers: list[str],
        mode: str = "parallel",
        trade_date: str | None = None,
        notify: bool = True,
        selected_analysts: list[str] | None = None,
    ) -> list[AnalysisResult]:
        """批量分析股票列表

        Args:
            tickers: 股票代码列表
            mode: 分析模式（'parallel' 或 'debate'）
            trade_date: 分析日期，默认今天
            notify: 是否推送通知
            selected_analysts: 指定分析师（并行模式）

        Returns:
            AnalysisResult 列表（成功 + 失败的都包含）
        """
        if trade_date is None:
            trade_date = datetime.now().strftime("%Y-%m-%d")

        logger.info(f"Pipeline: analyzing {len(tickers)} stocks with mode={mode}, workers={self._max_workers}")
        results: list[AnalysisResult] = []

        def _analyze_single(ticker: str) -> AnalysisResult:
            try:
                return self._engine.analyze(
                    ticker, trade_date, mode=mode,
                    selected_analysts=selected_analysts,
                )
            except Exception as e:
                logger.error(f"Pipeline: analysis failed for {ticker}: {e}")
                from finmind.agents.common.states import FinalDecision
                from finmind.agents.common.states import AnalysisResult
                decision = FinalDecision(action="HOLD", confidence=0.0, reasoning=str(e), position_size=0.0)
                return AnalysisResult(
                    ticker=ticker, trade_date=trade_date, market="CN",
                    mode=mode, analyst_signals=[],
                    final_decision=decision,
                    report_markdown=f"# {ticker} Analysis Failed\n\nError: {e}",
                )

        with ThreadPoolExecutor(max_workers=self._max_workers) as executor:
            futures = {executor.submit(_analyze_single, t): t for t in tickers}
            for future in as_completed(futures):
                ticker = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                    logger.info(f"Pipeline: {ticker} → {result.final_decision['action']}")
                except Exception as e:
                    logger.error(f"Pipeline: unexpected error for {ticker}: {e}")

        self._save_results(results)

        if notify and results:
            self._send_notifications(results, trade_date)

        return results

    def run_market_review(
        self,
        markets: list[str] | None = None,
        notify: bool = True,
    ) -> list[MarketReviewResult]:
        """生成市场综述报告"""
        markets = markets or ["CN"]
        reviews = []
        for market in markets:
            try:
                review = self._generate_market_review(market)
                reviews.append(review)
                if notify:
                    self.dispatcher.dispatch(
                        title=f"{market} 市场综述",
                        content=review.report_markdown,
                    )
            except Exception as e:
                logger.error(f"Market review failed for {market}: {e}")
        return reviews

    def _generate_market_review(self, market: str) -> MarketReviewResult:
        from finmind.llm.litellm_client import LiteLLMClient
        client = LiteLLMClient(model=self._config.get("litellm_model", "gpt-4.1-mini"))
        date = datetime.now().strftime("%Y-%m-%d")
        try:
            content = client.complete([{
                "role": "user",
                "content": f"请生成 {date} {market} 市场的简要综述和策略建议（中文，300字以内）。"
            }])
        except Exception as e:
            content = f"市场综述生成失败: {e}"

        return MarketReviewResult(
            date=date,
            market=market,
            summary=content[:200],
            strategy_suggestion=content[200:] if len(content) > 200 else "",
            report_markdown=f"# {market} 市场综述 {date}\n\n{content}",
        )

    def _save_results(self, results: list[AnalysisResult]) -> None:
        """保存分析结果到数据库"""
        db_url = self._config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
        try:
            from finmind.storage.database import get_engine, get_session
            from finmind.storage.models import Base
            from finmind.storage.repositories.analysis_repo import AnalysisRepository
            from datetime import date
            engine = get_engine(db_url)
            Base.metadata.create_all(engine)
            with get_session(engine) as session:
                repo = AnalysisRepository(session)
                for result in results:
                    signals_json = [
                        {"analyst_name": s.analyst_name, "direction": s.direction,
                         "confidence": s.confidence, "reasoning": s.reasoning}
                        for s in result.analyst_signals
                    ]
                    repo.save(
                        ticker=result.ticker,
                        trade_date=date.fromisoformat(result.trade_date),
                        mode=result.mode,
                        signals_json=signals_json,
                        decision_json=dict(result.final_decision),
                        report_md=result.report_markdown,
                    )
        except Exception as e:
            logger.warning(f"Failed to save results to database: {e}")

    def _send_notifications(self, results: list[AnalysisResult], trade_date: str) -> None:
        """批量推送分析结果"""
        buy_list = [r for r in results if r.final_decision["action"] == "BUY"]
        sell_list = [r for r in results if r.final_decision["action"] == "SELL"]
        hold_list = [r for r in results if r.final_decision["action"] == "HOLD"]

        summary_lines = [
            f"# FinMind 每日分析报告 {trade_date}",
            f"共分析 {len(results)} 只股票",
            "",
            f"## 买入建议 ({len(buy_list)} 只)",
        ]
        for r in buy_list:
            summary_lines.append(f"- **{r.ticker}** 置信度 {r.final_decision.get('confidence', 0):.0%}")

        summary_lines += [f"\n## 卖出建议 ({len(sell_list)} 只)"]
        for r in sell_list:
            summary_lines.append(f"- **{r.ticker}** 置信度 {r.final_decision.get('confidence', 0):.0%}")

        summary_lines += [f"\n## 持有观望 ({len(hold_list)} 只)"]
        for r in hold_list[:5]:
            summary_lines.append(f"- {r.ticker}")

        summary = "\n".join(summary_lines)
        self.dispatcher.dispatch(title=f"FinMind 分析 {trade_date}", content=summary)

        for result in results:
            if result.analyst_signals:
                self.dispatcher.dispatch(
                    title=f"{result.ticker} 个股分析报告",
                    content=result.report_markdown,
                )
