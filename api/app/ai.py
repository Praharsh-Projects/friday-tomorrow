from __future__ import annotations

import re

from app.ai_providers import AIProviderChain, redact_sensitive_data
from app.config import Settings
from app.models import SupportCategory
from app.schemas import AIStructuredSuggestion, AssistResponse


class SupportAIService:
    def __init__(
        self,
        settings: Settings,
        *,
        provider_chain: AIProviderChain | None = None,
    ) -> None:
        self.settings = settings
        self.provider_chain = provider_chain or AIProviderChain(settings)

    def assist(
        self, description: str, categories: list[SupportCategory]
    ) -> AssistResponse:
        sanitized = redact_sensitive_data(description)
        allowed_ids = {category.id for category in categories}
        allowed = "\n".join(
            f"- {category.id}: {category.label_sv} / {category.label_en}"
            for category in categories
        )

        def fallback_value() -> AIStructuredSuggestion:
            response = deterministic_fallback(sanitized, categories)
            return AIStructuredSuggestion(
                category_id=response.category_id,
                summary=response.summary,
                confidence=response.confidence,
            )

        result = self.provider_chain.generate(
            schema=AIStructuredSuggestion,
            system_prompt=(
                "Classify a fintech customer support request. Return one exact categoryId "
                "from the allowed list, a neutral editable summary in the customer's language "
                "(maximum 140 characters), and confidence from 0 to 1. Do not infer account "
                "data or provide financial advice.\nAllowed categories:\n" + allowed
            ),
            user_prompt=sanitized,
            fallback=fallback_value,
        )
        if result.value.category_id not in allowed_ids:
            fallback = fallback_value()
            return AssistResponse(**fallback.model_dump(), mode="fallback")
        return AssistResponse(**result.value.model_dump(), mode=result.mode)


def deterministic_fallback(
    description: str, categories: list[SupportCategory]
) -> AssistResponse:
    normalized = " ".join(description.split())
    lowered = normalized.casefold()
    scored = [
        (
            sum(1 for keyword in category.keywords_json if keyword.casefold() in lowered),
            -category.sort_order,
            category,
        )
        for category in categories
    ]
    scored.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
    score, _, selected = scored[0] if scored else (0, 0, None)
    if selected is None:
        raise ValueError("At least one support category is required")
    if score == 0:
        selected = next(
            (category for category in categories if category.id == "cat-other"), selected
        )
    summary = _editable_summary(normalized)
    confidence = min(0.92, 0.68 + score * 0.08) if score else 0.4
    return AssistResponse(
        category_id=selected.id,
        summary=summary,
        confidence=confidence,
        mode="fallback",
    )


def _editable_summary(text: str) -> str:
    text = text.strip()
    if not text:
        return "Support request"
    first_sentence = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
    if len(first_sentence) > 140:
        shortened = first_sentence[:137].rsplit(" ", 1)[0]
        first_sentence = (shortened or first_sentence[:137]) + "..."
    return first_sentence[0].upper() + first_sentence[1:]
