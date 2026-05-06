import pandas as pd


def test_source_attempt_serializes_success_and_failure():
    from data.health import SourceAttempt

    success = SourceAttempt(source="efinance", status="success", rows=2)
    failure = SourceAttempt(source="akshare", status="failed", error="timeout")

    assert success.to_dict() == {"source": "efinance", "status": "success", "rows": 2}
    assert failure.to_dict() == {
        "source": "akshare",
        "status": "failed",
        "error": "timeout",
    }


def test_fetch_result_exposes_successful_source():
    from data.health import FetchResult, SourceAttempt

    result = FetchResult(
        data=pd.DataFrame([{"close": 10.0}]),
        source="efinance",
        attempts=[SourceAttempt("efinance", "success", rows=1)],
    )
    assert result.source == "efinance"
    assert result.audit["attempts"][0]["rows"] == 1


def test_format_error_redacts_sensitive_values_and_truncates_long_messages():
    from data.health import format_error

    raw = RuntimeError("request failed token=super-secret-value " + "x" * 300)
    message = format_error(raw, max_length=120)

    assert message.startswith("RuntimeError: request failed")
    assert "super-secret-value" not in message
    assert "token=<redacted>" in message
    assert len(message) <= 120
