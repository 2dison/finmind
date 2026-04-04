from pathlib import Path

from agents.common.states import AnalysisResult, FinalDecision
from pipeline.pipeline import AnalysisPipeline
from storage.database import get_engine, get_session
from storage.repositories.analysis_repo import AnalysisRepository


def _fake_result(ticker: str, trade_date: str) -> AnalysisResult:
    decision: FinalDecision = {
        "action": "HOLD",
        "confidence": 0.55,
        "reasoning": "db-integration-test",
        "position_size": 0.0,
    }
    return AnalysisResult(
        ticker=ticker,
        trade_date=trade_date,
        market="CN",
        mode="parallel",
        analyst_signals=[],
        final_decision=decision,
        report_markdown=f"# {ticker}\n\nintegration test",
    )


def test_pipeline_persists_results_to_sqlite(tmp_path):
    db_file = Path(tmp_path) / "pipeline_integration.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    trade_date = "2026-04-04"

    pipeline = AnalysisPipeline(config={"database_url": db_url, "max_workers": 1})

    class FakeEngine:
        def analyze(self, ticker, *args, **kwargs):
            return _fake_result(ticker, trade_date)

    pipeline._engine = FakeEngine()

    results = pipeline.run(["600519", "000858"], mode="parallel", trade_date=trade_date, notify=False)

    assert len(results) == 2
    assert db_file.exists()

    engine = get_engine(db_url)
    with get_session(engine) as session:
        repo = AnalysisRepository(session)
        records_600519 = repo.find_by_ticker("600519")
        records_000858 = repo.find_by_ticker("000858")

    assert len(records_600519) == 1
    assert len(records_000858) == 1
