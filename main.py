"""FinMind CLI 入口"""
import os
from dataclasses import asdict
from datetime import datetime
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

app = typer.Typer(
    name="finmind",
    help="🧠 FinMind - 融合多智能体的智能股票助手",
    add_completion=False,
)
console = Console()


def _get_config():
    from config import get_config
    return get_config()


@app.command()
def analyze(
    tickers: str = typer.Argument(
        ...,
        help="股票代码，多只用逗号分隔，如 '600519,000858,AAPL'",
    ),
    mode: str = typer.Option(
        "parallel",
        "--mode", "-m",
        help="分析模式：parallel（名投顾并行）或 debate（辩论式深度）",
    ),
    date: Optional[str] = typer.Option(
        None,
        "--date", "-d",
        help="分析日期 YYYY-MM-DD，默认今天",
    ),
    analysts: Optional[str] = typer.Option(
        None,
        "--analysts", "-a",
        help="指定分析师（仅并行模式），逗号分隔，如 'warren_buffett,technicals'",
    ),
    notify: bool = typer.Option(
        False,
        "--notify/--no-notify",
        help="是否发送推送通知",
    ),
    output: str = typer.Option(
        "console",
        "--output", "-o",
        help="输出方式：console 或 markdown",
    ),
    output_dir: str = typer.Option(
        "./results",
        "--output-dir",
        help="Markdown 文件保存目录",
    ),
):
    """分析单只或多只股票，输出投资建议"""
    config = _get_config()
    ticker_list = [t.strip() for t in tickers.split(",") if t.strip()]

    if not ticker_list:
        console.print("[red]错误：请提供至少一只股票代码[/red]")
        raise typer.Exit(code=1)

    selected = [a.strip() for a in analysts.split(",")] if analysts else None

    console.print(Panel(
        f"[bold cyan]FinMind 股票分析[/bold cyan]\n"
        f"股票：{', '.join(ticker_list)}\n"
        f"模式：{'名投顾并行' if mode == 'parallel' else '辩论式深度'}\n"
        f"日期：{date or datetime.now().strftime('%Y-%m-%d')}",
        title="分析启动",
    ))

    with console.status("[bold green]正在分析中..."):
        from pipeline.pipeline import AnalysisPipeline
        pipeline = AnalysisPipeline(config=config)
        results = pipeline.run(
            ticker_list,
            mode=mode,
            trade_date=date,
            notify=notify,
            selected_analysts=selected,
        )

    table = Table(title="分析结果汇总", show_header=True)
    table.add_column("股票", style="cyan")
    table.add_column("操作", style="bold")
    table.add_column("置信度", justify="right")
    table.add_column("仓位", justify="right")
    table.add_column("耗时(s)", justify="right")

    for result in results:
        action = result.final_decision["action"]
        action_style = "green" if action == "BUY" else "red" if action == "SELL" else "yellow"
        table.add_row(
            result.ticker,
            f"[{action_style}]{action}[/{action_style}]",
            f"{result.final_decision.get('confidence', 0):.0%}",
            f"{result.final_decision.get('position_size', 0):.1%}",
            f"{result.elapsed_seconds:.1f}",
        )

    console.print(table)

    if output == "markdown":
        os.makedirs(output_dir, exist_ok=True)
        for result in results:
            filename = f"{output_dir}/{result.ticker}_{result.trade_date}.md"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(result.report_markdown)
            console.print(f"[green]报告已保存：{filename}[/green]")
    else:
        for result in results:
            console.print(Panel(
                Markdown(result.report_markdown),
                title=f"{result.ticker} 详细报告",
                expand=False,
            ))


@app.command()
def schedule(
    markets: str = typer.Option(
        "CN",
        "--markets",
        help="需要调度的市场，逗号分隔，如 'CN,HK,US'",
    ),
    run_once: bool = typer.Option(
        False,
        "--run-once",
        help="立即执行一次并退出（不启动常驻调度）",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="强制执行（忽略交易日检查）",
    ),
):
    """启动定时分析调度器"""
    config = _get_config()
    if not config.get("schedule_enabled") and not run_once:
        console.print("[yellow]提示：SCHEDULE_ENABLED 未设置为 true，使用 --run-once 立即执行一次[/yellow]")
        raise typer.Exit(code=0)

    from pipeline.pipeline import AnalysisPipeline
    from scheduler.scheduler import FinMindScheduler

    pipeline = AnalysisPipeline(config=config)
    scheduler = FinMindScheduler(pipeline=pipeline, config=config)

    market_list = [m.strip() for m in markets.split(",") if m.strip()]

    if run_once:
        for market in market_list:
            console.print(f"[cyan]立即执行 {market} 市场分析...[/cyan]")
            scheduler.run_once(market=market, force=force)
    else:
        schedule_times = {m: config["schedule_times"].get(m, "15:30") for m in market_list}
        console.print(f"[green]启动调度器：{schedule_times}[/green]")
        scheduler.start(schedule_config=schedule_times)


def _format_detail_value(key: str, value: object) -> str:
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, float):
        if key in ("initial_capital", "final_capital"):
            return f"{value:,.0f}"
        if key == "annual_return":
            return f"{value:+.2%}"
        return f"{value:,.2f}"
    if isinstance(value, int):
        return str(value)
    return str(value)


def _finish_backtest_run(run_id: str | None, db_url: str, output_json: dict) -> None:
    if run_id is None:
        return
    try:
        from storage.database import get_engine, get_session
        from storage.repositories.run_repo import RunRepository

        with get_session(get_engine(db_url)) as session:
            RunRepository(session).finish(run_id, output_json=output_json)
    except Exception as exc:
        console.print(f"[yellow]警告：无法更新运行记录：{exc}[/yellow]")


def _fail_backtest_run(run_id: str | None, db_url: str, error_message: str) -> None:
    if run_id is None:
        return
    try:
        from storage.database import get_engine, get_session
        from storage.repositories.run_repo import RunRepository

        with get_session(get_engine(db_url)) as session:
            RunRepository(session).fail(run_id, error_message)
    except Exception as exc:
        console.print(f"[yellow]警告：无法标记运行失败：{exc}[/yellow]")


def _save_backtest_result(
    db_url: str,
    metrics,
    strategy: str,
    run_id: str | None,
    input_snapshot_json: dict,
    model_config_json: dict,
    data_sources_json: dict | None = None,
) -> None:
    from storage.database import ensure_database, get_engine, get_session
    from storage.repositories.backtest_repo import BacktestRepository

    engine = get_engine(db_url)
    ensure_database(engine)
    with get_session(engine) as session:
        BacktestRepository(session).save(
            ticker=metrics.ticker,
            strategy=strategy,
            period=metrics.period,
            metrics_json=asdict(metrics),
            run_id=run_id,
            input_snapshot_json=input_snapshot_json,
            model_config_json=model_config_json,
            data_sources_json=data_sources_json or {},
        )


@app.command()
def backtest(
    ticker: Optional[str] = typer.Option(
        None,
        "--ticker", "-t",
        help="股票代码（不填则回测所有历史记录）",
    ),
    tickers: Optional[str] = typer.Option(
        None,
        "--tickers",
        help="股票代码（可与 --ticker 相同语义的多代码写法，逗号分隔）；与 --ticker 二选一",
    ),
    start: Optional[str] = typer.Option(
        None,
        "--start",
        help="回测开始日期 YYYY-MM-DD",
    ),
    end: Optional[str] = typer.Option(
        None,
        "--end",
        help="回测结束日期 YYYY-MM-DD",
    ),
    capital: float = typer.Option(
        100000.0,
        "--capital", "-c",
        help="初始资金",
    ),
    hold_days: int = typer.Option(
        5,
        "--hold-days",
        help="每笔交易持有天数",
    ),
    exit_rule: str = typer.Option(
        "fixed_days",
        "--exit-rule",
        help="退出规则：fixed_days / signal_flip / mixed",
    ),
    take_profit: Optional[float] = typer.Option(
        None,
        "--take-profit",
        help="止盈阈值（比例），可选",
    ),
    stop_loss: Optional[float] = typer.Option(
        None,
        "--stop-loss",
        help="止损阈值（比例），可选",
    ),
    fee_rate: float = typer.Option(
        0.0,
        "--fee-rate",
        help="单边手续费率",
    ),
    slippage_rate: float = typer.Option(
        0.0,
        "--slippage-rate",
        help="滑点比例",
    ),
    signals_file: Optional[str] = typer.Option(
        None,
        "--signals-file",
        help="信号 CSV 路径（提供则从文件回测，而非数据库）",
    ),
    prices_file: Optional[str] = typer.Option(
        None,
        "--prices-file",
        help="价格 CSV 路径（可选；缺省时尝试自动拉取）",
    ),
    output: str = typer.Option(
        "console",
        "--output", "-o",
        help="console 仅终端表格；markdown/json 另写入报告目录下的 md、json、csv 文件",
    ),
    output_dir: str = typer.Option(
        "./results/backtests",
        "--output-dir",
        help="Markdown / JSON 报告输出目录",
    ),
):
    """基于历史分析记录进行策略回测"""
    from backtest.engine import BacktestEngine
    from backtest.reporter import BacktestReporter, trade_records_and_equity_from_details
    from backtest.types import BacktestConfig

    if ticker is not None and tickers is not None:
        console.print("[red]错误：请只使用 --ticker 或 --tickers 其中一个[/red]")
        raise typer.Exit(code=1)

    out_norm = output.strip().lower()
    if out_norm not in ("console", "markdown", "json"):
        console.print("[red]错误：--output 仅支持 console / markdown / json[/red]")
        raise typer.Exit(code=1)

    allowed_exit = {"fixed_days", "signal_flip", "mixed"}
    if exit_rule not in allowed_exit:
        console.print(
            f"[red]错误：--exit-rule 必须是 {', '.join(sorted(allowed_exit))} 之一[/red]"
        )
        raise typer.Exit(code=1)

    selected_ticker: Optional[str] = ticker or tickers

    display_symbol = (
        "CSV 信号"
        if signals_file
        else (selected_ticker or "全部")
    )

    console.print(Panel(
        f"[bold]FinMind 回测[/bold]\n"
        f"股票：{display_symbol}\n"
        f"区间：{start or '最早'} ~ {end or '最新'}\n"
        f"初始资金：{capital:,.0f}",
        title="回测启动",
    ))

    bt_config = BacktestConfig(
        initial_capital=capital,
        hold_days=hold_days,
        exit_rule=exit_rule,  # type: ignore[arg-type]
        take_profit=take_profit,
        stop_loss=stop_loss,
        fee_rate=fee_rate,
        slippage_rate=slippage_rate,
    )

    config = _get_config()
    run_id = None
    db_url = config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))
    run_input = {
        "ticker": ticker,
        "tickers": tickers,
        "start": start,
        "end": end,
        "capital": capital,
        "hold_days": hold_days,
        "exit_rule": exit_rule,
        "take_profit": take_profit,
        "stop_loss": stop_loss,
        "fee_rate": fee_rate,
        "slippage_rate": slippage_rate,
        "signals_file": signals_file,
        "prices_file": prices_file,
        "output": out_norm,
    }
    try:
        from runtime.run_context import RunContext
        from storage.database import ensure_database, get_engine, get_session
        from storage.repositories.run_repo import RunRepository

        db_engine = get_engine(db_url)
        ensure_database(db_engine)
        with get_session(db_engine) as session:
            ctx = RunContext(
                repo=RunRepository(session),
                run_type="backtest",
                input_json=run_input,
                config_json=config,
            )
            run_id = ctx.start()
    except Exception as exc:
        console.print(f"[yellow]警告：无法创建运行记录：{exc}[/yellow]")

    try:
        engine = BacktestEngine(initial_capital=capital, config=bt_config)
        with console.status("[bold green]回测计算中..."):
            if signals_file:
                try:
                    metrics = engine.run_from_csv(
                        signals_file=signals_file,
                        prices_file=prices_file,
                        config=bt_config,
                    )
                except FileNotFoundError as exc:
                    missing = getattr(exc, "filename", None) or (
                        exc.args[0] if exc.args else None
                    )
                    path_show = str(missing) if missing is not None else "（未知路径）"
                    error_message = f"找不到回测文件：{path_show}"
                    console.print(f"[red]错误：{error_message}[/red]")
                    _fail_backtest_run(run_id, db_url, error_message)
                    raise typer.Exit(code=1)
                except ValueError as exc:
                    error_message = f"信号 CSV 格式无效：{exc}"
                    console.print(f"[red]错误：{error_message}[/red]")
                    _fail_backtest_run(run_id, db_url, error_message)
                    raise typer.Exit(code=1)
            else:
                try:
                    metrics = engine.run_from_db(
                        ticker=selected_ticker,
                        start_date=start,
                        end_date=end,
                        db_url=db_url,
                    )
                except RuntimeError as exc:
                    error_message = str(exc)
                    console.print(f"[red]错误：{error_message}[/red]")
                    _fail_backtest_run(run_id, db_url, error_message)
                    raise typer.Exit(code=1)

        run_output = {
            "ticker": metrics.ticker,
            "period": metrics.period,
            "total_return": metrics.total_return,
            "trade_count": metrics.trade_count,
        }
        data_sources = metrics.details.get("data_sources", {}) if metrics.details else {}

        table = Table(title="回测结果", show_header=True)
        table.add_column("指标", style="cyan")
        table.add_column("数值", justify="right")

        rows = [
            ("股票/组合", metrics.ticker),
            ("回测区间", metrics.period),
            ("总收益率", f"{metrics.total_return:+.2%}"),
            ("最大回撤", f"{metrics.max_drawdown:.2%}"),
            ("夏普比率", f"{metrics.sharpe_ratio:.2f}"),
            ("胜率", f"{metrics.win_rate:.2%}"),
            ("交易次数", str(metrics.trade_count)),
        ]
        for name, value in rows:
            table.add_row(name, value)

        detail_labels = {
            "initial_capital": "初始资金",
            "final_capital": "最终资金",
            "annual_return": "年化收益率",
            "annual_return_unreliable": "年化收益（区间过短，仅供参考）",
            "skipped_signals": "跳过信号数",
            "missing_price_signals": "缺少价格信号数",
        }
        skip_detail_keys = frozenset({"trades", "equity_curve"})
        if metrics.details:
            for key in sorted(metrics.details.keys()):
                if key in skip_detail_keys:
                    continue
                label = detail_labels.get(key, key)
                val = metrics.details[key]
                table.add_row(label, _format_detail_value(key, val))

        console.print(table)

        if out_norm in ("markdown", "json"):
            trade_rows, equity_rows = trade_records_and_equity_from_details(metrics.details)
            report_params = {
                "ticker": ticker,
                "tickers": tickers,
                "start": start,
                "end": end,
                "capital": capital,
                "hold_days": hold_days,
                "exit_rule": exit_rule,
                "take_profit": take_profit,
                "stop_loss": stop_loss,
                "fee_rate": fee_rate,
                "slippage_rate": slippage_rate,
                "signals_file": signals_file,
                "prices_file": prices_file,
                "output": out_norm,
                "run_id": run_id,
                "data_sources": data_sources,
            }
            paths = BacktestReporter(output_dir).write_all(
                metrics, trade_rows, equity_rows, report_params
            )
            for label, path in paths.items():
                console.print(f"[green]{label}：[cyan]{path}[/cyan][/green]")

        from runtime.run_context import sanitize_config

        sanitized_config = sanitize_config(config)
        _save_backtest_result(
            db_url=db_url,
            metrics=metrics,
            strategy=exit_rule,
            run_id=run_id,
            input_snapshot_json=run_input,
            model_config_json=sanitized_config,
            data_sources_json=data_sources,
        )
        _finish_backtest_run(run_id, db_url, run_output)

        if run_id is not None:
            console.print(f"[cyan]运行 ID：{run_id}[/cyan]")
    except typer.Exit:
        raise
    except Exception as exc:
        error_message = str(exc) or exc.__class__.__name__
        console.print(f"[red]错误：{error_message}[/red]")
        _fail_backtest_run(run_id, db_url, error_message)
        raise typer.Exit(code=1) from exc


@app.command()
def market_review(
    markets: str = typer.Option(
        "CN",
        "--markets",
        help="市场列表，逗号分隔",
    ),
    notify: bool = typer.Option(
        False,
        "--notify/--no-notify",
        help="是否推送通知",
    ),
):
    """生成市场综述报告"""
    market_list = [m.strip() for m in markets.split(",") if m.strip()]
    config = _get_config()

    with console.status("[bold green]生成市场综述..."):
        from pipeline.pipeline import AnalysisPipeline
        pipeline = AnalysisPipeline(config=config)
        reviews = pipeline.run_market_review(markets=market_list, notify=notify)

    for review in reviews:
        console.print(Panel(
            Markdown(review.report_markdown),
            title=f"{review.market} 市场综述 {review.date}",
        ))


@app.command()
def watchlist(
    action: str = typer.Argument(
        ...,
        help="操作：add/remove/list",
    ),
    ticker: Optional[str] = typer.Argument(
        None,
        help="股票代码",
    ),
    market: str = typer.Option(
        "CN",
        "--market",
        help="市场：CN/HK/US",
    ),
    tags: Optional[str] = typer.Option(
        None,
        "--tags",
        help="标签，逗号分隔",
    ),
):
    """管理自选股列表"""
    config = _get_config()
    db_url = config.get("database_url", "sqlite:///finmind.db")

    from storage.database import get_engine, get_session
    from storage.models import Base
    from storage.repositories.watchlist_repo import WatchlistRepository

    engine = get_engine(db_url)
    Base.metadata.create_all(engine)

    with get_session(engine) as session:
        repo = WatchlistRepository(session)

        if action == "add":
            if not ticker:
                console.print("[red]请提供股票代码[/red]")
                raise typer.Exit(1)
            tag_list = [t.strip() for t in tags.split(",")] if tags else []
            repo.add(ticker.upper(), market=market, tags=tag_list)
            console.print(f"[green]已添加 {ticker} ({market}) 到自选股[/green]")

        elif action == "remove":
            if not ticker:
                console.print("[red]请提供股票代码[/red]")
                raise typer.Exit(1)
            repo.remove(ticker.upper())
            console.print(f"[yellow]已从自选股移除 {ticker}[/yellow]")

        elif action == "list":
            items = repo.list_all()
            table = Table(title="自选股列表")
            table.add_column("股票", style="cyan")
            table.add_column("市场")
            table.add_column("标签")
            table.add_column("添加时间")
            for item in items:
                table.add_row(
                    item.ticker,
                    item.market,
                    ", ".join(item.tags or []),
                    str(item.added_at)[:19] if item.added_at else "",
                )
            console.print(table)
        else:
            console.print(f"[red]未知操作：{action}，支持：add/remove/list[/red]")
            raise typer.Exit(1)


def _missing_sqlite_database_file(db_url: str) -> str | None:
    from pathlib import Path

    from sqlalchemy.engine import make_url

    url = make_url(db_url)
    if url.get_backend_name() != "sqlite":
        return None
    if not url.database or url.database == ":memory:":
        return None

    database_path = Path(url.database)
    if database_path.exists():
        return None
    return str(database_path)


@app.command("run-status")
def run_status(
    run_id: str = typer.Argument(..., help="运行 ID"),
):
    """查询运行记录状态"""
    import json

    config = _get_config()
    db_url = config.get("database_url", os.getenv("DATABASE_URL", "sqlite:///finmind.db"))

    missing_db = _missing_sqlite_database_file(db_url)
    if missing_db is not None:
        console.print(f"[red]运行数据库不存在：{missing_db}[/red]")
        raise typer.Exit(code=1)

    from runtime.run_context import sanitize_config
    from storage.database import get_engine, get_session
    from storage.repositories.run_repo import RunRepository

    engine = get_engine(db_url)
    with get_session(engine) as session:
        record = RunRepository(session).get_by_run_id(run_id)
        if record is None:
            console.print(f"[red]未找到运行记录：{run_id}[/red]")
            raise typer.Exit(code=1)

        table = Table(title="运行记录", show_header=True)
        table.add_column("字段", style="cyan")
        table.add_column("值")
        table.add_row("run_id", record.run_id)
        table.add_row("类型", record.run_type)
        table.add_row("状态", record.status)
        table.add_row("开始时间", str(record.started_at or ""))
        table.add_row("结束时间", str(record.finished_at or ""))
        if record.error_message:
            table.add_row("错误", record.error_message)
        console.print(table)

        details = {
            "input": record.input_json or {},
            "config": sanitize_config(record.config_json or {}),
            "output": record.output_json or {},
            "artifacts": record.artifact_json or {},
        }
        console.print(Markdown("```json\n" + json.dumps(details, ensure_ascii=False, indent=2, default=str) + "\n```"))


def main():
    app()


if __name__ == "__main__":
    main()
