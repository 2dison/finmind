"""FinMind CLI 入口"""
import os
import sys
from datetime import datetime
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich import print as rprint

app = typer.Typer(
    name="finmind",
    help="🧠 FinMind - 融合多智能体的智能股票助手",
    add_completion=False,
)
console = Console()


def _get_config():
    from finmind.config import get_config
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

    with console.status("[bold green]正在分析中...") as status:
        from finmind.pipeline.pipeline import AnalysisPipeline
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

    from finmind.pipeline.pipeline import AnalysisPipeline
    from finmind.scheduler.scheduler import FinMindScheduler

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


@app.command()
def backtest(
    ticker: Optional[str] = typer.Option(
        None,
        "--ticker", "-t",
        help="股票代码（不填则回测所有历史记录）",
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
):
    """基于历史分析记录进行策略回测"""
    from finmind.backtest.engine import BacktestEngine

    console.print(Panel(
        f"[bold]FinMind 回测[/bold]\n"
        f"股票：{ticker or '全部'}\n"
        f"区间：{start or '最早'} ~ {end or '最新'}\n"
        f"初始资金：{capital:,.0f}",
        title="回测启动",
    ))

    engine = BacktestEngine(initial_capital=capital)
    with console.status("[bold green]回测计算中..."):
        metrics = engine.run_from_db(
            ticker=ticker,
            start_date=start,
            end_date=end,
        )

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

    if metrics.details:
        table.add_row("初始资金", f"{metrics.details.get('initial_capital', 0):,.0f}")
        table.add_row("最终资金", f"{metrics.details.get('final_capital', 0):,.0f}")

    console.print(table)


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
        from finmind.pipeline.pipeline import AnalysisPipeline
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

    from finmind.storage.database import get_engine, get_session
    from finmind.storage.models import Base
    from finmind.storage.repositories.watchlist_repo import WatchlistRepository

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


def main():
    app()


if __name__ == "__main__":
    main()
