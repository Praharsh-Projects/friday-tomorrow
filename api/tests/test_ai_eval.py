from __future__ import annotations

from app.ai_eval import run_ai_evaluation
from app.config import Settings


def test_offline_ai_evaluation_is_deterministic_and_complete() -> None:
    report = run_ai_evaluation(
        Settings(ai_provider_order="fallback", auto_seed=False), suite="offline"
    )

    assert report.status == "passed"
    assert report.provider == "fallback"
    assert report.score == 1
    assert len(report.checks) == 8
    assert all(check.passed for check in report.checks)
