"""定时调度器 - 基于 schedule 库的本地调度"""
import os
import time
import random
from datetime import datetime
from loguru import logger


class FinMindScheduler:
    """FinMind 定时分析调度器

    支持：
    - 按市场设置不同的分析时间
    - 随机延迟避免并发冲击
    - 交易日判断（通过 exchange-calendars）
    """

    def __init__(self, pipeline=None, config: dict | None = None):
        self._pipeline = pipeline
        self._config = config or {}

    def _is_trading_day(self, market: str = "CN") -> bool:
        """判断今天是否是交易日"""
        try:
            import exchange_calendars as xcals
            market_map = {"CN": "XSHG", "HK": "XHKG", "US": "XNYS"}
            calendar = xcals.get_calendar(market_map.get(market, "XSHG"))
            today = datetime.now().strftime("%Y-%m-%d")
            return calendar.is_session(today)
        except Exception as e:
            logger.warning(f"Cannot check trading day: {e}, assuming yes")
            return True

    def _get_tickers(self) -> list[str]:
        """从环境变量或配置获取股票列表"""
        env_list = os.getenv("STOCK_LIST", "")
        if env_list:
            return [t.strip() for t in env_list.split(",") if t.strip()]
        return self._config.get("stock_list", [])

    def _run_analysis(self, market: str = "CN"):
        """执行一次分析"""
        if not self._is_trading_day(market):
            logger.info(f"Today is not a trading day for {market}, skipping")
            return

        delay = random.randint(0, 60)
        logger.info(f"Starting {market} analysis in {delay}s...")
        time.sleep(delay)

        tickers = self._get_tickers()
        if not tickers:
            logger.warning("No tickers configured, skipping analysis")
            return

        mode = self._config.get("default_analysis_mode", "parallel")
        logger.info(f"Running {mode} analysis for {len(tickers)} tickers: {tickers}")

        if self._pipeline:
            results = self._pipeline.run(tickers, mode=mode)
            logger.info(f"Analysis complete: {len(results)} results")

    def start(self, schedule_config: dict | None = None):
        """启动定时调度

        schedule_config 示例：
        {
            "CN": "15:30",
            "HK": "16:30",
            "US": "05:30",
        }
        """
        import schedule

        cfg = schedule_config or self._config.get("schedule_times", {"CN": "15:30"})
        logger.info(f"Starting scheduler with config: {cfg}")

        for market, time_str in cfg.items():
            schedule.every().day.at(time_str).do(self._run_analysis, market=market)
            logger.info(f"Scheduled {market} analysis at {time_str}")

        logger.info("Scheduler running. Press Ctrl+C to stop.")
        try:
            while True:
                schedule.run_pending()
                time.sleep(30)
        except KeyboardInterrupt:
            logger.info("Scheduler stopped.")

    def run_once(self, market: str = "CN", force: bool = False):
        """立即执行一次分析（忽略交易日检查）"""
        if force or self._is_trading_day(market):
            self._run_analysis(market)
        else:
            logger.info(f"Not a trading day for {market}. Use force=True to override.")
