from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal, cast
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response as BinaryResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.action_center import build_action_center
from app.ai_eval import run_ai_evaluation
from app.ai_providers import AIProviderChain
from app.audit import record_audit
from app.database import get_db
from app.document_intelligence import DocumentExplanationService, DocumentPassage
from app.document_receipt import (
    acknowledgement_receipt_id,
    build_acknowledgement_receipt_pdf,
    document_sha256,
)
from app.errors import APIError
from app.models import AIEvalRun, Document, DocumentChunk, OutboxEvent, User
from app.outbox import enqueue_outbox
from app.schemas import (
    ActionCenterResponse,
    DocumentCitationResponse,
    DocumentExplanationRequest,
    DocumentExplanationResponse,
    LabEvaluationListResponse,
    LabEvaluationRequest,
    LabEvaluationResponse,
    LabEvaluationSummary,
    LabEventListResponse,
    LabEventResponse,
    LabOutboxResponse,
    LabOverviewResponse,
    LabProviderResponse,
)
from app.security import get_current_user

intelligence_router = APIRouter(prefix="/v1")
DEMO_LAB_EMAIL = "demo@tomorrow.se"


def _request_id(request: Request) -> str:
    return request.state.request_id


def _locale(request: Request, user: User) -> Literal["sv", "en"]:
    requested = request.headers.get("Accept-Language", "").lower()
    if requested.startswith("en"):
        return "en"
    if requested.startswith("sv"):
        return "sv"
    return "en" if user.preferences.language == "en" else "sv"


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _require_lab_user(user: User) -> None:
    if user.email.casefold() != DEMO_LAB_EMAIL:
        raise APIError(
            403, "lab_not_available", "The engineering lab is not available for this account."
        )


@intelligence_router.get("/action-center", response_model=ActionCenterResponse)
def action_center(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionCenterResponse:
    value = build_action_center(db, user_id=user.id, language=_locale(request, user))
    return ActionCenterResponse.model_validate(value.model_dump())


@intelligence_router.post(
    "/documents/{document_id}/explanations", response_model=DocumentExplanationResponse
)
def explain_document(
    document_id: str,
    payload: DocumentExplanationRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentExplanationResponse:
    document = _owned_document(db, user.id, document_id)
    chunks = list(
        db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(DocumentChunk.ordinal)
        ).all()
    )
    passages = [
        DocumentPassage(
            chunk_id=chunk.id,
            page=chunk.page,
            section=chunk.section,
            text=chunk.text,
        )
        for chunk in chunks
    ]
    if not passages:
        passages = [
            DocumentPassage(
                chunk_id=f"derived-{document.id}",
                page=1,
                section=document.title,
                text=document.title,
            )
        ]
    chain = getattr(request.app.state, "ai_provider_chain", None)
    if not isinstance(chain, AIProviderChain):
        chain = AIProviderChain(request.app.state.settings)
    value = DocumentExplanationService(chain).explain(
        document_id=document.id,
        question=(payload.question or "").strip(),
        language=payload.language or _locale(request, user),
        passages=passages,
        request_id=_request_id(request),
    )
    record_audit(
        db,
        "document.explained",
        user_id=user.id,
        entity_type="document",
        entity_id=document.id,
        request_id=_request_id(request),
        data={"mode": value.mode, "safetyState": value.safety_state},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="document.explained",
        entity_type="document",
        entity_id=document.id,
        payload={"mode": value.mode, "safetyState": value.safety_state},
    )
    db.commit()
    return DocumentExplanationResponse(
        document_id=value.document_id,
        answer=value.answer,
        citations=[
            DocumentCitationResponse(
                chunk_id=citation.chunk_id,
                page=citation.page,
                section=citation.section,
                excerpt=citation.excerpt,
            )
            for citation in value.citations
        ],
        safety_state=value.safety_state,
        confidence=value.confidence,
        mode=value.mode,
        request_id=value.request_id,
    )


@intelligence_router.get("/documents/{document_id}/acknowledgement-receipt")
def document_acknowledgement_receipt(
    document_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BinaryResponse:
    document = _owned_document(db, user.id, document_id)
    if document.acknowledged_at is None:
        raise APIError(
            409,
            "document_not_acknowledged",
            "A receipt is available after you acknowledge the document.",
        )
    acknowledged_at = _utc(document.acknowledged_at)
    content_hash = document_sha256(document.content)
    receipt_id = acknowledgement_receipt_id(
        user_id=user.id,
        document_id=document.id,
        acknowledged_at=acknowledged_at,
        document_hash=content_hash,
    )
    pdf = build_acknowledgement_receipt_pdf(
        receipt_id=receipt_id,
        document_title=document.title,
        customer=f"{user.first_name} {user.last_name}",
        acknowledged_at=acknowledged_at,
        document_hash=content_hash,
        language=_locale(request, user),
    )
    record_audit(
        db,
        "document.acknowledgement_receipt_downloaded",
        user_id=user.id,
        entity_type="document",
        entity_id=document.id,
        request_id=_request_id(request),
        data={"receiptId": receipt_id},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="document.acknowledgement_receipt_downloaded",
        entity_type="document",
        entity_id=document.id,
        payload={"receiptId": receipt_id},
    )
    db.commit()
    return BinaryResponse(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{receipt_id}.pdf"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@intelligence_router.get("/lab/overview", response_model=LabOverviewResponse)
def lab_overview(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LabOverviewResponse:
    if user.email.casefold() != DEMO_LAB_EMAIL:
        return LabOverviewResponse(
            entitled=False,
            providers=[],
            outbox=LabOutboxResponse(pending=0, processed=0, failed=0),
            evaluations=LabEvaluationSummary(total=0, pass_rate=0, latest_at=None),
            capabilities=[],
        )
    settings = request.app.state.settings
    enabled = {item.strip().lower() for item in settings.ai_provider_order.split(",")}
    providers = [
        LabProviderResponse(
            id="ollama",
            enabled="ollama" in enabled,
            configured=_ollama_available(settings.ollama_base_url),
            model=settings.ollama_model,
        ),
        LabProviderResponse(
            id="google",
            enabled="google" in enabled,
            configured=bool(settings.effective_google_gemma_api_key),
            model=settings.google_gemma_model,
        ),
        LabProviderResponse(
            id="fallback",
            enabled=True,
            configured=True,
            model="deterministic-local",
        ),
    ]
    counts = {
        status: int(
            db.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.status == status)
            )
            or 0
        )
        for status in ("pending", "processed", "failed")
    }
    evals = list(
        db.scalars(select(AIEvalRun).order_by(AIEvalRun.created_at.desc()).limit(20)).all()
    )
    pass_rate = (
        sum(run.status == "passed" for run in evals) / len(evals) if evals else 0.0
    )
    return LabOverviewResponse(
        entitled=True,
        providers=providers,
        outbox=LabOutboxResponse(**counts),
        evaluations=LabEvaluationSummary(
            total=len(evals),
            pass_rate=round(pass_rate, 4),
            latest_at=_utc(evals[0].created_at) if evals else None,
        ),
        capabilities=[
            "resource-bound step-up",
            "transactional outbox",
            "grounded document citations",
            "deterministic AI fallback",
        ],
    )


@intelligence_router.get("/lab/events", response_model=LabEventListResponse)
def lab_events(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> LabEventListResponse:
    _require_lab_user(user)
    events = list(
        db.scalars(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(40)).all()
    )
    return LabEventListResponse(
        items=[
            LabEventResponse(
                id=event.id,
                type=event.event_type,
                source="outbox-worker",
                status=event.status,
                created_at=_utc(event.processed_at or event.created_at),
                detail=f"{event.entity_type} {event.entity_id}",
            )
            for event in events
        ]
    )


@intelligence_router.get("/lab/evals", response_model=LabEvaluationListResponse)
def lab_evaluations(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> LabEvaluationListResponse:
    _require_lab_user(user)
    runs = list(
        db.scalars(select(AIEvalRun).order_by(AIEvalRun.created_at.desc()).limit(20)).all()
    )
    return LabEvaluationListResponse(items=[_eval_response(run) for run in runs])


@intelligence_router.post("/lab/evals", response_model=LabEvaluationResponse)
def run_lab_evaluation(
    payload: LabEvaluationRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LabEvaluationResponse:
    _require_lab_user(user)
    report = run_ai_evaluation(request.app.state.settings, suite=payload.suite)
    run = AIEvalRun(
        id=str(uuid4()),
        user_id=user.id,
        suite=report.suite,
        provider=report.provider,
        status=report.status,
        score=report.score,
        duration_ms=report.duration_ms,
        results_json={"checks": [check.model_dump() for check in report.checks]},
    )
    db.add(run)
    db.flush()
    record_audit(
        db,
        "lab.ai_evaluation_completed",
        user_id=user.id,
        entity_type="ai_eval_run",
        entity_id=run.id,
        request_id=_request_id(request),
        data={"suite": run.suite, "status": run.status, "score": run.score},
    )
    enqueue_outbox(
        db,
        user_id=user.id,
        event_type="lab.ai_evaluation_completed",
        entity_type="ai_eval_run",
        entity_id=run.id,
        payload={"suite": run.suite, "status": run.status},
    )
    db.commit()
    return _eval_response(run)


def _eval_response(run: AIEvalRun) -> LabEvaluationResponse:
    return LabEvaluationResponse(
        id=run.id,
        suite=cast(Literal["offline", "provider"], run.suite),
        provider=run.provider,
        status=cast(Literal["passed", "failed"], run.status),
        score=run.score,
        duration_ms=run.duration_ms,
        results=run.results_json,
        created_at=_utc(run.created_at),
    )


def _owned_document(db: Session, user_id: str, document_id: str) -> Document:
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        raise APIError(404, "document_not_found", "The document could not be found.")
    return document


def _ollama_available(base_url: str) -> bool:
    try:
        response = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=0.75)
        return response.is_success
    except httpx.HTTPError:
        return False
