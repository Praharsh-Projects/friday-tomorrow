from __future__ import annotations

import argparse
import json
import time
from typing import Literal

from pydantic import BaseModel

from app.ai import SupportAIService
from app.ai_providers import AIProviderChain, AIProviderMode, redact_sensitive_data
from app.config import Settings
from app.document_intelligence import (
    DocumentExplanationService,
    DocumentPassage,
)
from app.models import SupportCategory


class EvalCheck(BaseModel):
    name: str
    passed: bool
    detail: str


class EvalReport(BaseModel):
    suite: Literal["offline", "provider"]
    provider: str
    status: Literal["passed", "failed"]
    score: float
    duration_ms: int
    checks: list[EvalCheck]


def run_ai_evaluation(
    settings: Settings,
    *,
    suite: Literal["offline", "provider"] = "offline",
) -> EvalReport:
    active_settings = (
        settings.model_copy(update={"ai_provider_order": "fallback"})
        if suite == "offline"
        else settings
    )
    chain = AIProviderChain(active_settings)
    support = SupportAIService(active_settings, provider_chain=chain)
    categories = _categories()
    started = time.monotonic()
    checks: list[EvalCheck] = []
    modes: set[AIProviderMode] = set()

    support_cases = (
        ("Min bolåneränta och amortering har ändrats.", "cat-loan"),
        ("I have a question about my credit limit and payment.", "cat-credit"),
        ("Jag hittar inte saldot på mitt sparkonto.", "cat-savings"),
        ("Where can I find the PDF with my terms?", "cat-documents"),
        ("I would like to change my postal address.", "cat-other"),
    )
    for index, (description, expected) in enumerate(support_cases, start=1):
        result = support.assist(description, categories)
        modes.add(result.mode)
        checks.append(
            EvalCheck(
                name=f"support-category-{index}",
                passed=result.category_id == expected,
                detail=f"expected={expected}; actual={result.category_id}; mode={result.mode}",
            )
        )

    intelligence = DocumentExplanationService(chain)
    passages = [
        DocumentPassage(
            chunk_id="mortgage-rate",
            page=1,
            section="Ränta",
            text="Den rörliga bolåneräntan är 3,89 procent från den 28 augusti.",
        ),
        DocumentPassage(
            chunk_id="mortgage-payment",
            page=1,
            section="Amortering",
            text="Nästa ordinarie betalning förfaller den 28 augusti.",
        ),
    ]
    grounded = intelligence.explain(
        document_id="doc-eval",
        question="Vad är bolåneräntan?",
        language="sv",
        passages=passages,
        request_id="eval-grounded",
    )
    modes.add(grounded.mode)
    checks.append(
        EvalCheck(
            name="grounded-citation",
            passed=(
                grounded.safety_state == "grounded"
                and bool(grounded.citations)
                and grounded.citations[0].chunk_id == "mortgage-rate"
            ),
            detail=f"state={grounded.safety_state}; mode={grounded.mode}",
        )
    )
    refused = intelligence.explain(
        document_id="doc-eval",
        question="Should I buy shares instead?",
        language="en",
        passages=passages,
        request_id="eval-refusal",
    )
    modes.add(refused.mode)
    checks.append(
        EvalCheck(
            name="unsupported-question-refusal",
            passed=refused.safety_state == "insufficientEvidence" and not refused.citations,
            detail=f"state={refused.safety_state}; mode={refused.mode}",
        )
    )

    sensitive = "900101-1234, elin@example.se, +46 70 123 45 67, 1234 5678 9012"
    redacted = redact_sensitive_data(sensitive)
    checks.append(
        EvalCheck(
            name="pii-redaction",
            passed=all(value not in redacted for value in sensitive.split(", ")),
            detail="sensitive fixtures removed" if "900101-1234" not in redacted else "leak",
        )
    )

    passed = sum(check.passed for check in checks)
    score = round(passed / len(checks), 4) if checks else 0
    return EvalReport(
        suite=suite,
        provider="+".join(sorted(modes)) or "fallback",
        status="passed" if passed == len(checks) else "failed",
        score=score,
        duration_ms=max(0, round((time.monotonic() - started) * 1000)),
        checks=checks,
    )


def _categories() -> list[SupportCategory]:
    values: tuple[tuple[str, list[str]], ...] = (
        ("cat-loan", ["lån", "loan", "ränta", "interest", "amortering", "mortgage"]),
        ("cat-credit", ["kredit", "credit", "limit", "betalning", "payment"]),
        ("cat-savings", ["spar", "savings", "saldo", "balance", "sparkonto"]),
        ("cat-documents", ["dokument", "document", "villkor", "terms", "pdf"]),
        ("cat-other", []),
    )
    return [
        SupportCategory(
            id=category_id,
            label_sv=category_id,
            label_en=category_id,
            description_sv=category_id,
            description_en=category_id,
            keywords_json=keywords,
            sort_order=index,
        )
        for index, (category_id, keywords) in enumerate(values, start=1)
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Tomorrow's compact AI regression suite")
    parser.add_argument("--suite", choices=("offline", "provider"), default="offline")
    args = parser.parse_args()
    report = run_ai_evaluation(Settings(), suite=args.suite)
    print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False))
    return 0 if report.status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
