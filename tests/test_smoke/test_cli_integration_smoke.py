from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

from typer.testing import CliRunner

import main
from agents.common.states import AnalysisResult, BacktestMetrics, FinalDecision
from backtest.engine import BacktestEngine
from storage.database import get_engine, get_session
from storage.models import AnalysisRecord, BacktestResult, Base, RunRecord


runner = CliRunner()


def _fake_analysis_result(ticker: str) -> AnalysisResult:
    decision: FinalDecision = {
        "action": "HOLD",
        "confidence": 0.5,
        "reasoning": "cli-smoke",
        "position_size": 0.0,
    }
    return AnalysisResult(
        ticker=ticker,
        trade_date="2026-04-04",
        market="CN",
        mode="parallel",
        analyst_signals=[],
        final_decision=decision,
        report_markdown=f"# {ticker} cli smoke",
    )


def test_cli_analyze_command_smoke(monkeypatch):
    class FakePipeline:
        def __init__(self, config=None):
            self.config = config or {}

        def run(self, tickers, mode="parallel", trade_date=None, notify=False, selected_analysts=None):
            return [_fake_analysis_result(t) for t in tickers]

    monkeypatch.setattr("pipeline.pipeline.AnalysisPipeline", FakePipeline)
    monkeypatch.setattr(main, "_get_config", lambda: {"max_workers": 1})

    result = runner.invoke(main.app, ["analyze", "600519,000858", "--no-notify"])
    assert result.exit_code == 0
    assert "600519" in result.stdout
    assert "000858" in result.stdout
    assert "HOLD" in result.stdout


def test_cli_watchlist_list_smoke(tmp_path, monkeypatch):
    db_file = Path(tmp_path) / "watchlist_smoke.db"
    monkeypatch.setattr(main, "_get_config", lambda: {"database_url": f"sqlite:///{db_file.as_posix()}"})

    add_result = runner.invoke(
        main.app,
        ["watchlist", "add", "600519", "--market", "CN", "--tags", "消费,白酒"],
    )
    assert add_result.exit_code == 0

    list_result = runner.invoke(main.app, ["watchlist", "list"])
    assert list_result.exit_code == 0
    assert "600519" in list_result.stdout


def test_cli_backtest_csv_smoke(tmp_path, monkeypatch):
    signals = tmp_path / "signals.csv"
    prices = tmp_path / "prices.csv"
    signals.write_text(
        "ticker,trade_date,action,position_size\n600519,2024-01-02,BUY,0.1\n",
        encoding="utf-8",
    )
    prices.write_text(
        "ticker,date,close\n600519,2024-01-02,100\n600519,2024-01-03,110\n",
        encoding="utf-8",
    )

    class FakeBacktestEngine:
        def __init__(self, initial_capital=100000.0, config=None):
            self.initial_capital = initial_capital

        def run_from_csv(self, signals_file, prices_file=None, config=None):
            return BacktestMetrics(
                "600519",
                "2024-01-02 ~ 2024-01-03",
                0.1,
                0.0,
                1.0,
                1.0,
                1,
                {"final_capital": 110000.0},
            )

    monkeypatch.setattr("backtest.engine.BacktestEngine", FakeBacktestEngine)
    result = runner.invoke(
        main.app,
        ["backtest", "--signals-file", str(signals), "--prices-file", str(prices)],
    )
    assert result.exit_code == 0
    assert "回测结果" in result.stdout
    assert "600519" in result.stdout


def test_cli_backtest_rejects_ticker_and_tickers_together():
    result = runner.invoke(
        main.app,
        ["backtest", "--ticker", "600519", "--tickers", "000858"],
    )
    assert result.exit_code != 0
    assert "请只使用 --ticker 或 --tickers 其中一个" in result.stdout


def test_cli_backtest_tickers_passes_full_string_to_db(monkeypatch):
    captured: dict = {}

    class FakeBacktestEngine:
        def __init__(self, initial_capital=100000.0, config=None):
            pass

        def run_from_db(self, ticker=None, start_date=None, end_date=None, db_url=None):
            captured["ticker"] = ticker
            return BacktestMetrics(
                "PORT",
                "N/A",
                0.0,
                0.0,
                0.0,
                0.0,
                0,
                {},
            )

    monkeypatch.setattr("backtest.engine.BacktestEngine", FakeBacktestEngine)
    result = runner.invoke(main.app, ["backtest", "--tickers", "600519,000858"])
    assert result.exit_code == 0
    assert captured.get("ticker") == "600519,000858"


def test_cli_backtest_tickers_comma_filters_db_records(tmp_path, monkeypatch):
    db_file = Path(tmp_path) / "cli_bt.db"
    url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)

    db_eng = get_engine(url)
    Base.metadata.create_all(db_eng)
    with get_session(db_eng) as session:
        for ticker, trade_d in [
            ("600519", date(2024, 1, 2)),
            ("000858", date(2024, 1, 3)),
            ("999999", date(2024, 1, 4)),
        ]:
            session.add(
                AnalysisRecord(
                    ticker=ticker,
                    trade_date=trade_d,
                    mode="parallel",
                    signals_json=[],
                    decision_json={"action": "HOLD", "position_size": 0.0},
                    report_md="",
                )
            )

    captured_batches: list = []
    orig_rf = BacktestEngine.run_from_records

    def grab(self, records, price_data=None, hold_days=None):
        captured_batches.append(records)
        return orig_rf(self, records, price_data=price_data, hold_days=hold_days)

    monkeypatch.setattr(BacktestEngine, "run_from_records", grab)

    result = runner.invoke(main.app, ["backtest", "--tickers", "600519,000858"])
    assert result.exit_code == 0
    assert len(captured_batches) == 1
    assert {r["ticker"] for r in captured_batches[0]} == {"600519", "000858"}


def test_cli_backtest_missing_signals_file_friendly_error(tmp_path, monkeypatch):
    db_file = tmp_path / "missing_signals_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    missing = tmp_path / "missing_signals.csv"
    result = runner.invoke(main.app, ["backtest", "--signals-file", str(missing)])
    assert result.exit_code == 1
    assert "找不到回测文件" in result.stdout
    collapsed = result.stdout.replace("\n", "")
    assert str(missing) in collapsed

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.run_type == "backtest"
        assert run.status == "failed"
        assert "找不到回测文件" in run.error_message


def test_cli_backtest_missing_prices_file_friendly_error(tmp_path):
    signals = tmp_path / "signals.csv"
    signals.write_text(
        "ticker,trade_date,action,position_size\n600519,2024-01-02,BUY,0.1\n",
        encoding="utf-8",
    )
    missing_prices = tmp_path / "no_prices.csv"
    result = runner.invoke(
        main.app,
        ["backtest", "--signals-file", str(signals), "--prices-file", str(missing_prices)],
    )
    assert result.exit_code == 1
    assert "找不到回测文件" in result.stdout
    collapsed = result.stdout.replace("\n", "")
    assert str(missing_prices) in collapsed


def test_cli_backtest_csv_runtime_error_marks_run_failed(tmp_path, monkeypatch):
    db_file = tmp_path / "csv_runtime_failed_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    signals = tmp_path / "signals.csv"
    signals.write_text(
        "ticker,trade_date,action,position_size\n600519,2024-01-02,BUY,0.1\n",
        encoding="utf-8",
    )

    def broken(self, signals_file, prices_file=None, config=None):
        raise RuntimeError("No data source succeeded")

    monkeypatch.setattr(BacktestEngine, "run_from_csv", broken)
    result = runner.invoke(main.app, ["backtest", "--signals-file", str(signals)])
    assert result.exit_code == 1
    assert "No data source succeeded" in result.stdout

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.run_type == "backtest"
        assert run.status == "failed"
        assert "No data source succeeded" in run.error_message


def test_cli_backtest_db_runtime_error_friendly_exit(tmp_path, monkeypatch):
    db_file = tmp_path / "db_runtime_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    def broken(self, ticker=None, start_date=None, end_date=None, db_url=None):
        raise RuntimeError("回测读取数据库失败：connection refused")

    monkeypatch.setattr(BacktestEngine, "run_from_db", broken)
    result = runner.invoke(main.app, ["backtest", "--ticker", "600519"])
    assert result.exit_code == 1
    assert "错误" in result.stdout
    assert "回测读取数据库失败" in result.stdout.replace("\n", "")

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.run_type == "backtest"
        assert run.status == "failed"
        assert "回测读取数据库失败" in run.error_message


def test_cli_backtest_signals_csv_missing_column_exits(tmp_path):
    bad = tmp_path / "bad_signals.csv"
    bad.write_text("ticker,trade_date\n600519,2024-01-02\n", encoding="utf-8")
    result = runner.invoke(main.app, ["backtest", "--signals-file", str(bad)])
    assert result.exit_code == 1
    assert "信号 CSV 格式无效" in result.stdout


def test_cli_backtest_signals_csv_invalid_action_exits(tmp_path):
    bad = tmp_path / "bad_signals.csv"
    bad.write_text(
        "ticker,trade_date,action,position_size\n600519,2024-01-02,FOO,0.1\n",
        encoding="utf-8",
    )
    result = runner.invoke(main.app, ["backtest", "--signals-file", str(bad)])
    assert result.exit_code == 1
    assert "信号 CSV 格式无效" in result.stdout


def test_cli_backtest_creates_run_record(tmp_path, monkeypatch):
    db_file = tmp_path / "backtest_run.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")

    class FakeBacktestEngine:
        def __init__(self, initial_capital=100000.0, config=None):
            self.initial_capital = initial_capital

        def run_from_db(self, ticker=None, start_date=None, end_date=None, db_url=None):
            return BacktestMetrics(
                "600519",
                "N/A",
                0.0,
                0.0,
                0.0,
                0.0,
                0,
                {
                    "final_capital": 100000.0,
                    "data_sources": {
                        "prices": {
                            "600519": {
                                "source": "fake",
                                "attempts": [
                                    {"source": "fake", "status": "success", "rows": 2}
                                ],
                            }
                        }
                    },
                },
            )

    monkeypatch.setattr("backtest.engine.BacktestEngine", FakeBacktestEngine)
    result = runner.invoke(main.app, ["backtest", "--ticker", "600519"])
    assert result.exit_code == 0

    engine = get_engine(f"sqlite:///{db_file.as_posix()}")
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.run_type == "backtest"
        assert run.status == "success"
        assert run.input_json["ticker"] == "600519"
        result = session.query(BacktestResult).one()
        assert result.run_id == run.run_id
        assert result.total_return == 0.0
        assert result.max_drawdown == 0.0
        assert result.sharpe_ratio == 0.0
        assert result.win_rate == 0.0
        assert result.trade_count == 0
        assert result.input_snapshot_json["ticker"] == "600519"
        assert result.data_sources_json == {
            "prices": {
                "600519": {
                    "source": "fake",
                    "attempts": [{"source": "fake", "status": "success", "rows": 2}],
                }
            }
        }


def test_cli_backtest_marks_run_failed_when_report_write_fails(tmp_path, monkeypatch):
    db_file = tmp_path / "report_failed_run.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    class FakeBacktestEngine:
        def __init__(self, initial_capital=100000.0, config=None):
            self.initial_capital = initial_capital

        def run_from_db(self, ticker=None, start_date=None, end_date=None, db_url=None):
            return BacktestMetrics(
                "600519",
                "N/A",
                0.0,
                0.0,
                0.0,
                0.0,
                0,
                {"final_capital": 100000.0},
            )

    monkeypatch.setattr("backtest.engine.BacktestEngine", FakeBacktestEngine)
    monkeypatch.setattr("backtest.reporter.BacktestReporter.write_all", MagicMock(side_effect=OSError("disk full")))

    result = runner.invoke(main.app, ["backtest", "--ticker", "600519", "--output", "markdown"])
    assert result.exit_code != 0

    engine = get_engine(db_url)
    with get_session(engine) as session:
        run = session.query(RunRecord).one()
        assert run.run_type == "backtest"
        assert run.status == "failed"
        assert "disk full" in run.error_message


def test_cli_run_status_displays_run_record(tmp_path, monkeypatch):
    db_file = tmp_path / "status.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr(main, "_get_config", lambda: {"database_url": db_url})

    engine = get_engine(db_url)
    Base.metadata.create_all(engine)
    with get_session(engine) as session:
        session.add(
            RunRecord(
                run_id="analysis_20260506_101500_abcd1234",
                run_type="analysis",
                status="success",
                input_json={"tickers": ["600519"]},
                config_json={"llm_provider": "openai", "openai_api_key": "sk-secret"},
                output_json={"result_count": 1},
            )
        )

    result = runner.invoke(main.app, ["run-status", "analysis_20260506_101500_abcd1234"])
    assert result.exit_code == 0
    assert "analysis_20260506_101500_abcd1234" in result.stdout
    assert "success" in result.stdout
    assert "600519" in result.stdout
    assert "***REDACTED***" in result.stdout
    assert "sk-secret" not in result.stdout


def test_cli_run_status_missing_returns_error(tmp_path, monkeypatch):
    db_file = tmp_path / "status_missing.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr(main, "_get_config", lambda: {"database_url": db_url})

    engine = get_engine(db_url)
    Base.metadata.create_all(engine)

    result = runner.invoke(main.app, ["run-status", "missing"])
    assert result.exit_code == 1
    assert "未找到运行记录" in result.stdout


def test_cli_run_status_missing_sqlite_database_does_not_create_file(tmp_path, monkeypatch):
    db_file = tmp_path / "does_not_exist.db"
    monkeypatch.setattr(main, "_get_config", lambda: {"database_url": f"sqlite:///{db_file.as_posix()}"})

    result = runner.invoke(main.app, ["run-status", "missing"])
    assert result.exit_code == 1
    assert "运行数据库不存在" in result.stdout
    assert not db_file.exists()
