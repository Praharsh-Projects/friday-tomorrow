from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace
from typing import Literal

from pydantic import BaseModel, Field

from app.ai_providers import AIProviderChain, AIProviderMode, redact_sensitive_data

SafetyState = Literal["grounded", "insufficientEvidence", "blocked"]


@dataclass(frozen=True)
class DocumentPassage:
    chunk_id: str
    page: int
    section: str
    text: str


class _GroundedDraft(BaseModel):
    answer: str = Field(min_length=1, max_length=1600)
    citation_ids: list[str] = Field(min_length=1, max_length=3)
    confidence: float = Field(ge=0, le=1)


class DocumentCitationValue(BaseModel):
    chunk_id: str
    page: int
    section: str
    excerpt: str


class ExplanationValue(BaseModel):
    document_id: str
    answer: str
    citations: list[DocumentCitationValue]
    safety_state: SafetyState
    confidence: float = Field(ge=0, le=1)
    mode: AIProviderMode
    request_id: str


class DocumentExplanationService:
    def __init__(self, provider_chain: AIProviderChain) -> None:
        self.provider_chain = provider_chain

    def explain(
        self,
        *,
        document_id: str,
        question: str,
        language: Literal["sv", "en"],
        passages: list[DocumentPassage],
        request_id: str,
    ) -> ExplanationValue:
        ranked = rank_passages(question, passages)
        if not question.strip() and passages:
            ranked = [(passage, 0.6) for passage in passages]
        if not ranked:
            return ExplanationValue(
                document_id=document_id,
                answer=(
                    "Jag hittar inte stöd för det i dokumentet. "
                    "Kontakta support om du behöver hjälp."
                    if language == "sv"
                    else "I cannot find support for that in this document. "
                    "Contact support for help."
                ),
                citations=[],
                safety_state="insufficientEvidence",
                confidence=0,
                mode="fallback",
                request_id=request_id,
            )

        top = [
            replace(passage, text=_localized_text(passage.text, language))
            for passage, _score in ranked[:3]
        ]
        allowed_ids = {passage.chunk_id for passage in top}
        context = "\n\n".join(
            f"[{item.chunk_id}] Page {item.page}, {item.section}: {item.text}" for item in top
        )
        sanitized_question = redact_sensitive_data(question)

        def fallback() -> _GroundedDraft:
            return _extractive_fallback(sanitized_question, top, ranked[0][1], language)

        result = self.provider_chain.generate(
            schema=_GroundedDraft,
            system_prompt=(
                "Explain only what the supplied financial-document excerpts explicitly say. "
                "Do not give financial advice, infer missing facts, calculate account values, or "
                "cite an identifier that is not present. Answer in Swedish when language=sv and "
                "English when language=en. Keep the answer concise and plain."
            ),
            user_prompt=f"language={language}\nquestion={sanitized_question}\nexcerpts:\n{context}",
            fallback=fallback,
        )

        citation_ids = list(dict.fromkeys(result.value.citation_ids))
        if not citation_ids or any(chunk_id not in allowed_ids for chunk_id in citation_ids):
            result = type(result)(
                value=fallback(),
                mode="fallback",
                latency_ms=result.latency_ms,
            )
            citation_ids = result.value.citation_ids

        passage_by_id = {passage.chunk_id: passage for passage in top}
        citations = [
            DocumentCitationValue(
                chunk_id=chunk_id,
                page=passage_by_id[chunk_id].page,
                section=passage_by_id[chunk_id].section,
                excerpt=_excerpt(passage_by_id[chunk_id].text),
            )
            for chunk_id in citation_ids
        ]
        return ExplanationValue(
            document_id=document_id,
            answer=result.value.answer,
            citations=citations,
            safety_state="grounded",
            confidence=result.value.confidence,
            mode=result.mode,
            request_id=request_id,
        )


_WORDS = re.compile(r"[^\W\d_]{2,}", re.UNICODE)
_STOP_WORDS = {
    "att",
    "and",
    "are",
    "av",
    "can",
    "de",
    "den",
    "det",
    "din",
    "en",
    "ett",
    "eller",
    "for",
    "from",
    "från",
    "har",
    "hur",
    "i",
    "is",
    "kan",
    "med",
    "när",
    "och",
    "på",
    "som",
    "the",
    "this",
    "till",
    "vad",
    "var",
    "what",
    "when",
    "where",
    "vilka",
    "vilken",
    "your",
    "är",
}

_BILINGUAL_PASSAGE = re.compile(
    r"^\s*\[\[sv\]\](?P<sv>.*?)\s*\[\[en\]\](?P<en>.*?)\s*$", re.DOTALL
)


def rank_passages(
    question: str,
    passages: list[DocumentPassage],
) -> list[tuple[DocumentPassage, float]]:
    query_terms = _terms(question)
    if not query_terms:
        return []
    query_counts = Counter(query_terms)
    ranked: list[tuple[DocumentPassage, float]] = []
    for passage in passages:
        section_terms = Counter(_terms(passage.section))
        document_terms = Counter(_terms(f"{passage.section} {passage.text}"))
        overlap = sum(min(count, document_terms[term]) for term, count in query_counts.items())
        if overlap:
            coverage = overlap / max(1, sum(query_counts.values()))
            density = overlap / max(1, sum(document_terms.values()))
            section_overlap = sum(
                min(count, section_terms[term]) for term, count in query_counts.items()
            )
            # One incidental shared word must not be enough to answer an unrelated question.
            if coverage >= 0.34:
                # Section headings are curator-supplied document structure, so they
                # appropriately break near-ties such as a rate summary vs. a broad
                # terms overview without inventing semantic relevance.
                score = coverage * 0.85 + density * 0.15 + min(0.12, section_overlap * 0.06)
                ranked.append((passage, round(score, 4)))
    return sorted(ranked, key=lambda entry: (-entry[1], entry[0].page, entry[0].chunk_id))


def _terms(text: str) -> list[str]:
    return [term for term in _WORDS.findall(text.casefold()) if term not in _STOP_WORDS]


def _localized_text(text: str, language: Literal["sv", "en"]) -> str:
    """Return the requested source-language passage without translating it.

    Demo chunks deliberately carry parallel Swedish and English source text.  The
    fallback can therefore remain extractive, which makes every answer directly
    traceable to an authorised passage even without a model provider.
    """

    match = _BILINGUAL_PASSAGE.match(text)
    if match is None:
        return text
    return match.group(language).strip()


def _extractive_fallback(
    question: str,
    passages: list[DocumentPassage],
    score: float,
    language: Literal["sv", "en"],
) -> _GroundedDraft:
    del question
    first = passages[0]
    lead = "Dokumentet säger: " if language == "sv" else "The document says: "
    return _GroundedDraft(
        answer=f"{lead}{first.text.strip()}",
        citation_ids=[first.chunk_id],
        confidence=max(0.45, min(0.88, round(score, 2))),
    )


def _excerpt(text: str, limit: int = 240) -> str:
    normalized = " ".join(text.split())
    if len(normalized) <= limit:
        return normalized
    shortened = normalized[: limit - 3].rsplit(" ", 1)[0]
    return f"{shortened or normalized[: limit - 3]}..."
