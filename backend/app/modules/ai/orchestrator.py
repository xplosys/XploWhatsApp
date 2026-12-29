"""Runs the assistant: picks providers, retries, falls back, and validates answers.

Preparing the chain needs the database (keys, catalogue); running it does not, so the
caller can hold no transaction open while the providers think.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal, Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.config import get_settings
from app.modules.ai import catalogue, registry
from app.modules.ai.assistant import AssistantConfig
from app.modules.ai.catalogue import CallRecord
from app.modules.ai.models import ModelKind
from app.modules.ai.prompt import REPLY_SCHEMA, Passage, customer_text, grounding_text, system_prompt
from app.modules.ai.providers.base import GenerateRequest, ProviderError, ProviderTimeout, Turn, Usage
from app.modules.ai.validator import BookingRequest, Feedback, LeadCapture, validate


class BookingPrompt(Protocol):
    """The appointments section for the prompt and the times a reply may mention."""

    prompt: str
    grounding: str


@dataclass(frozen=True)
class ChainStep:
    provider: str
    model: str
    key: registry.ResolvedKey | None
    skip_reason: str | None = None


@dataclass
class Attempt:
    provider: str
    model: str
    outcome: str  # ok | invalid | skipped | <error code>
    detail: str | None = None
    usage: Usage = field(default_factory=Usage)
    key_source: str | None = None
    latency_ms: int = 0


@dataclass
class Outcome:
    kind: Literal["reply", "handover"]
    text: str
    reason: str  # answered, needs_human, all_failed, ...
    provider: str | None = None
    model: str | None = None
    out_of_scope: bool = False
    attempts: list[Attempt] = field(default_factory=list)
    sources: list[dict[str, object]] = field(default_factory=list)
    retrieval: dict[str, object] | None = None
    # An appointment action the assistant asked for (only when booking was offered).
    booking: BookingRequest | None = None
    # "none", "wrap_up" or "goodbye" (see prompt.CLOSING_KINDS), and what the customer
    # said about the service, if anything.
    closing: str = "none"
    feedback: Feedback | None = None
    # A sales lead the assistant spotted (only when the business turned lead capture on).
    lead: LeadCapture | None = None

    def provenance(self) -> dict[str, object]:
        extra: dict[str, object] = {}
        if self.closing != "none":
            extra["closing"] = self.closing
        if self.feedback is not None:
            extra["feedback"] = self.feedback.as_dict()
        return {
            **extra,
            "sources": self.sources,
            "retrieval": self.retrieval,
            "provider": self.provider,
            "model": self.model,
            "reason": self.reason,
            "out_of_scope": self.out_of_scope,
            "attempts": [
                {"provider": a.provider, "model": a.model, "outcome": a.outcome, "detail": a.detail}
                for a in self.attempts
            ],
        }


async def prepare_chain(
    session: AsyncSession, tenant_id: uuid.UUID, config: AssistantConfig
) -> list[ChainStep]:
    configs = await registry.provider_configs(session, tenant_id)
    steps: list[ChainStep] = []
    for choice in config.chain:
        provider = str(choice.provider)
        model = await catalogue.find_model(session, provider, choice.model)
        if model is None or not model.active or model.kind != ModelKind.CHAT:
            steps.append(ChainStep(provider, choice.model, None, "model_unavailable"))
            continue
        key = await registry.resolve_key(session, tenant_id, configs.get(provider))
        steps.append(ChainStep(provider, choice.model, key, None if key else "provider_not_ready"))
    return steps


async def run(
    steps: list[ChainStep],
    config: AssistantConfig,
    *,
    business_name: str,
    default_language: str,
    turns: list[Turn],
    knowledge: Sequence[Passage] = (),
    retrieval: dict[str, object] | None = None,
    booking: BookingPrompt | None = None,
    feedback_asked: bool = False,
    greet_name: str | None = None,
) -> Outcome:
    outcome = await _run(
        steps,
        config,
        business_name=business_name,
        default_language=default_language,
        turns=turns,
        knowledge=knowledge,
        retrieval=retrieval,
        booking=booking,
        feedback_asked=feedback_asked,
        greet_name=greet_name,
    )
    metrics.observe_ai(outcome.attempts)
    return outcome


async def _run(
    steps: list[ChainStep],
    config: AssistantConfig,
    *,
    business_name: str,
    default_language: str,
    turns: list[Turn],
    knowledge: Sequence[Passage] = (),
    retrieval: dict[str, object] | None = None,
    booking: BookingPrompt | None = None,
    feedback_asked: bool = False,
    greet_name: str | None = None,
) -> Outcome:
    settings = get_settings()
    request_base = GenerateRequest(
        model="",
        system=system_prompt(
            config,
            business_name=business_name,
            default_language=default_language,
            knowledge=knowledge,
            booking=booking.prompt if booking else None,
            feedback_asked=feedback_asked,
            greet_name=greet_name,
        ),
        turns=turns,
        max_output_tokens=settings.ai_max_output_tokens,
        response_schema=REPLY_SCHEMA,
    )
    grounding = grounding_text(config, knowledge)
    if booking is not None:
        grounding += "\n" + booking.grounding  # free times and the customer's own appointments
    said = customer_text(turns)
    sources = [p.source() for p in knowledge]
    attempts: list[Attempt] = []
    for index, step in enumerate(steps):
        # A timeout already cost the full wait; with another model to try, move on
        # instead of making the customer wait the same time again.
        has_fallback = any(later.key is not None for later in steps[index + 1 :])
        if step.key is None:
            attempts.append(Attempt(step.provider, step.model, "skipped", step.skip_reason))
            continue
        adapter = registry.build(step.provider, step.key.api_key)
        request = GenerateRequest(**{**request_base.__dict__, "model": step.model})
        for attempt_no in range(1, max(1, settings.ai_attempts_per_provider) + 1):
            started = time.monotonic()
            try:
                result = await adapter.generate(request)
            except ProviderError as exc:
                attempts.append(
                    Attempt(
                        step.provider,
                        step.model,
                        exc.code,
                        str(exc)[:300],
                        exc.usage or Usage(),
                        step.key.key_source,
                        int((time.monotonic() - started) * 1000),
                    )
                )
                retry = exc.retryable and not (isinstance(exc, ProviderTimeout) and has_fallback)
                if retry and attempt_no < settings.ai_attempts_per_provider:
                    await asyncio.sleep(min(0.5 * attempt_no, 2.0))
                    continue
                break
            latency = int((time.monotonic() - started) * 1000)
            verdict = validate(
                result.text, max_chars=config.max_reply_chars, grounding=grounding, customer=said
            )
            if verdict.kind == "invalid":
                attempts.append(
                    Attempt(
                        step.provider,
                        step.model,
                        "invalid",
                        "; ".join(verdict.issues),
                        result.usage,
                        step.key.key_source,
                        latency,
                    )
                )
                break  # a different model may do better; this one already had its chance
            attempts.append(
                Attempt(step.provider, step.model, "ok", None, result.usage, step.key.key_source, latency)
            )
            if verdict.kind == "handover":
                return Outcome(
                    "handover",
                    verdict.text or config.handover_message,
                    "needs_human",
                    step.provider,
                    step.model,
                    attempts=attempts,
                    sources=sources,
                    retrieval=retrieval,
                    lead=verdict.lead if config.lead_capture_enabled else None,
                )
            return Outcome(
                "reply",
                verdict.text,
                "answered",
                step.provider,
                step.model,
                verdict.out_of_scope,
                attempts,
                sources,
                retrieval,
                verdict.booking if booking is not None else None,
                closing=verdict.closing if config.closing_enabled else "none",
                feedback=verdict.feedback,
                lead=verdict.lead if config.lead_capture_enabled else None,
            )
    return Outcome(
        "handover",
        config.handover_message,
        "all_failed",
        attempts=attempts,
        sources=sources,
        retrieval=retrieval,
    )


def call_records(
    outcome: Outcome, *, purpose: str, conversation_id: uuid.UUID | None = None
) -> list[CallRecord]:
    return [
        CallRecord(
            provider=a.provider,
            model=a.model,
            key_source=a.key_source or "",
            usage=a.usage,
            outcome=a.outcome,
            purpose=purpose,
            latency_ms=a.latency_ms,
            conversation_id=conversation_id,
        )
        for a in outcome.attempts
        if a.outcome != "skipped"
    ]
