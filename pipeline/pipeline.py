"""分析流水线 - 批量分析 + 并发控制 + 错误隔离"""
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from loguru import logger
from agents.common.states import AnalysisResult, MarketReviewResult
from agents.engine import AnalysisEngine
from notification.dispatcher import NotificationDispatcher
from runtime.run_context import RunContext, sanitize_config

TOOL_DATA_SOURCES_AUDIT = {
    "analysis_tools": "runtime tool calls include audit payloads when get_stock_data is used"
}


def _build_dispatcher() -> NotificationDispatcher:
    """根据环境变量构建推送 Dispatcher"""
    from notification.channels.wecom import WecomChannel
    from notification.channels.feishu import FeishuChannel
    from notification.channels.telegram import TelegramChannel
    from notification.channels.discord import DiscordChannel
    from notification.channels.email_channel import EmailChannel
    from notification.channels.dingtalk import DingtalkChannel
    from notification.channels.webhook import WebhookChannel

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

        run_id = None
        input_snapshot_json = {
            "tickers": tickers,
            "mode": mode,
            "trade_date": trade_date,
            "notify": notify,
            "selected_analysts": selected_analysts or [],
        }
        model_config_json = self._config
        db_url = self._config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
        try:
            from storage.database import ensure_database, get_engine, get_session
            from storage.repositories.run_repo import RunRepository

            engine = get_engine(db_url)
            ensure_database(engine)
            with get_session(engine) as session:
                repo = RunRepository(session)
                run_context = RunContext(
                    repo=repo,
                    run_type="analysis",
                    input_json=input_snapshot_json,
                    config_json=self._config,
                )
                run_id = run_context.start()
        except Exception as exc:
            logger.warning(f"Failed to create run record: {exc}")

        results: list[AnalysisResult] = []
        try:
            logger.info(f"Pipeline: analyzing {len(tickers)} stocks with mode={mode}, workers={self._max_workers}")

            def _analyze_single(ticker: str) -> AnalysisResult:
                try:
                    return self._engine.analyze(
                        ticker, trade_date, mode=mode,
                        selected_analysts=selected_analysts,
                    )
                except Exception as e:
                    logger.error(f"Pipeline: analysis failed for {ticker}: {e}")
                    from agents.common.states import FinalDecision
                    from agents.common.states import AnalysisResult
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

            for result in results:
                self._append_audit_section(result, run_id)

            self._save_results(
                results,
                run_id=run_id,
                input_snapshot_json=input_snapshot_json,
                model_config_json=model_config_json,
                db_url=db_url,
            )

            if notify and results:
                self._send_notifications(results, trade_date)

            failure_count = self._count_failed_results(results, total_count=len(tickers))
            self._finish_run(
                run_id=run_id,
                db_url=db_url,
                status=self._status_from_failure_count(failure_count, total_count=len(tickers)),
                output_json={"result_count": len(results), "failure_count": failure_count},
            )
        except Exception as exc:
            self._fail_run(run_id=run_id, db_url=db_url, exc=exc)
            raise

        return results

    def run_market_review(
        self,
        markets: list[str] | None = None,
        notify: bool = True,
    ) -> list[MarketReviewResult]:
        """生成市场综述报告"""
        markets = markets or ["CN"]
        run_id = None
        input_snapshot_json = {"markets": markets, "notify": notify}
        model_config_json = self._config
        db_url = self._config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
        try:
            from storage.database import ensure_database, get_engine, get_session
            from storage.repositories.run_repo import RunRepository

            engine = get_engine(db_url)
            ensure_database(engine)
            with get_session(engine) as session:
                ctx = RunContext(
                    repo=RunRepository(session),
                    run_type="market_review",
                    input_json=input_snapshot_json,
                    config_json=self._config,
                )
                run_id = ctx.start()
        except Exception as exc:
            logger.warning(f"Failed to create market review run record: {exc}")

        reviews = []
        failed_markets: list[str] = []
        try:
            for market in markets:
                try:
                    review = self._generate_market_review(market)
                    self._append_market_review_audit_section(review, run_id)
                    reviews.append(review)
                    if notify:
                        self.dispatcher.dispatch(
                            title=f"{market} 市场综述",
                            content=review.report_markdown,
                        )
                except Exception as e:
                    failed_markets.append(market)
                    logger.error(f"Market review failed for {market}: {e}")

            self._save_market_reviews(
                reviews,
                run_id=run_id,
                input_snapshot_json=input_snapshot_json,
                model_config_json=model_config_json,
                db_url=db_url,
            )
            self._finish_run(
                run_id=run_id,
                db_url=db_url,
                status=self._status_from_failure_count(len(failed_markets), total_count=len(markets)),
                output_json={
                    "review_count": len(reviews),
                    "markets": [review.market for review in reviews],
                    "failed_markets": failed_markets,
                },
            )
        except Exception as exc:
            self._fail_run(run_id=run_id, db_url=db_url, exc=exc)
            raise
        return reviews

    def _save_market_reviews(
        self,
        reviews: list[MarketReviewResult],
        run_id: str | None = None,
        input_snapshot_json: dict | None = None,
        model_config_json: dict | None = None,
        db_url: str | None = None,
    ) -> None:
        """保存市场综述到数据库"""
        db_url = db_url or self._config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
        try:
            from storage.database import get_engine, get_session
            from storage.models import Base, MarketReview

            engine = get_engine(db_url)
            Base.metadata.create_all(engine)
            with get_session(engine) as session:
                for review in reviews:
                    session.add(
                        MarketReview(
                            run_id=run_id,
                            review_date=date.fromisoformat(review.date),
                            market=review.market,
                            review_md=review.report_markdown,
                            input_snapshot_json=input_snapshot_json,
                            model_config_json=sanitize_config(model_config_json or {}),
                            data_sources_json=TOOL_DATA_SOURCES_AUDIT,
                        )
                    )
        except Exception as e:
            logger.warning(f"Failed to save market reviews to database: {e}")
            raise

    def _generate_market_review(self, market: str) -> MarketReviewResult:
        from llm.litellm_client import LiteLLMClient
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

    def _save_results(
        self,
        results: list[AnalysisResult],
        run_id: str | None = None,
        input_snapshot_json: dict | None = None,
        model_config_json: dict | None = None,
        db_url: str | None = None,
    ) -> None:
        """保存分析结果到数据库"""
        db_url = db_url or self._config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
        try:
            from storage.database import get_engine, get_session
            from storage.models import Base
            from storage.repositories.analysis_repo import AnalysisRepository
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
                        run_id=run_id,
                        input_snapshot_json=input_snapshot_json,
                        model_config_json=sanitize_config(model_config_json or {}),
                        data_sources_json=TOOL_DATA_SOURCES_AUDIT,
                    )
        except Exception as e:
            logger.warning(f"Failed to save results to database: {e}")
            raise

    def _append_audit_section(self, result: AnalysisResult, run_id: str | None) -> None:
        audit_heading = "## 运行审计"
        provider = self._config.get("llm_provider", "openai")
        quick_model = self._config.get("quick_model", "")
        deep_model = self._config.get("deep_model", "")
        run_text = run_id or "未记录"
        section = "\n".join(
            [
                "",
                audit_heading,
                "",
                f"- 运行 ID：`{run_text}`",
                f"- 模型供应商：`{provider}`",
                f"- 快速模型：`{quick_model}`",
                f"- 深度模型：`{deep_model}`",
                "- 数据来源：由数据工具按市场选择，并在数据源失败时记录降级原因。",
                "",
            ]
        )
        report_markdown = result.report_markdown
        audit_start = report_markdown.find(audit_heading)
        if audit_start >= 0:
            report_markdown = report_markdown[:audit_start]
        result.report_markdown = report_markdown.rstrip() + "\n" + section

    def _append_market_review_audit_section(
        self, review: MarketReviewResult, run_id: str | None
    ) -> None:
        audit_heading = "## 运行审计"
        run_text = run_id or "未记录"
        section = "\n".join(
            [
                "",
                audit_heading,
                "",
                f"- 运行 ID：`{run_text}`",
                "- 数据来源：由数据工具按市场选择，并在数据源失败时记录降级原因。",
                "",
            ]
        )
        report_markdown = review.report_markdown
        audit_start = report_markdown.find(audit_heading)
        if audit_start >= 0:
            report_markdown = report_markdown[:audit_start]
        review.report_markdown = report_markdown.rstrip() + "\n" + section

    def _count_failed_results(self, results: list[AnalysisResult], total_count: int) -> int:
        missing_count = max(total_count - len(results), 0)
        return missing_count + sum(1 for result in results if self._is_failed_result(result))

    def _is_failed_result(self, result: AnalysisResult) -> bool:
        first_line = result.report_markdown.splitlines()[0] if result.report_markdown else ""
        return "Analysis Failed" in first_line

    def _status_from_failure_count(self, failure_count: int, total_count: int) -> str:
        if total_count > 0 and failure_count >= total_count:
            return "failed"
        if failure_count > 0:
            return "partial_success"
        return "success"

    def _finish_run(
        self,
        run_id: str | None,
        db_url: str,
        status: str,
        output_json: dict,
    ) -> None:
        if run_id is None:
            return
        try:
            from storage.database import get_engine, get_session
            from storage.repositories.run_repo import RunRepository

            engine = get_engine(db_url)
            with get_session(engine) as session:
                RunRepository(session).finish(
                    run_id,
                    status=status,
                    output_json=output_json,
                    artifact_json={},
                )
        except Exception as exc:
            logger.warning(f"Failed to finish run record {run_id}: {exc}")
            raise

    def _fail_run(self, run_id: str | None, db_url: str, exc: Exception) -> None:
        if run_id is None:
            return
        try:
            from storage.database import get_engine, get_session
            from storage.repositories.run_repo import RunRepository

            engine = get_engine(db_url)
            with get_session(engine) as session:
                RunRepository(session).fail(run_id, str(exc))
        except Exception as fail_exc:
            logger.warning(f"Failed to mark run record {run_id} as failed: {fail_exc}")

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
