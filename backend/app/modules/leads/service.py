"""Lead rules: who may own a lead, the history written for every change, and the
currency a business uses by default."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import Forbidden, NotFound, ValidationFailed
from app.modules.audit.service import record
from app.modules.conversations.inbox import active_member
from app.modules.conversations.models import Contact, Conversation
from app.modules.leads.models import CLOSED_STATUSES, Lead, LeadActivity, LeadStatus

# ISO 4217 code a business in this country most likely quotes prices in. Only a
# default for the form; any three-letter code can be stored.
COUNTRY_CURRENCY = {
    "IN": "INR",
    "GB": "GBP",
    "US": "USD",
    "AE": "AED",
    "SA": "SAR",
    "SG": "SGD",
    "AU": "AUD",
    "CA": "CAD",
    "NZ": "NZD",
    "ZA": "ZAR",
    "NG": "NGN",
    "KE": "KES",
    "BR": "BRL",
    "MX": "MXN",
    "ID": "IDR",
    "MY": "MYR",
    "PK": "PKR",
    "BD": "BDT",
    "LK": "LKR",
    "NP": "NPR",
    "DE": "EUR",
    "FR": "EUR",
    "ES": "EUR",
    "IT": "EUR",
    "NL": "EUR",
    "IE": "EUR",
}


def default_currency(country: str | None) -> str | None:
    return COUNTRY_CURRENCY.get((country or "").upper())


def clean_currency(code: str | None) -> str | None:
    if code is None or not code.strip():
        return None
    code = code.strip().upper()
    if len(code) != 3 or not code.isalpha():
        raise ValidationFailed(
            "Use a three-letter currency code such as INR or USD.", code="invalid_currency"
        )
    return code


async def check_owner(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    *,
    actor_id: uuid.UUID,
    can_assign_others: bool,
    current: uuid.UUID | None,
    new: uuid.UUID | None,
) -> None:
    """The same rule as conversations: without the assign permission a person may take
    an unowned lead or let go of their own."""
    if new == current:
        return
    if not can_assign_others:
        taking = new == actor_id and current is None
        letting_go = new is None and current == actor_id
        if not (taking or letting_go):
            raise Forbidden(
                "You can take unowned leads or let go of your own. "
                "A supervisor or admin can reassign others.",
                code="lead_owner_not_allowed",
            )
    if new is not None and not await active_member(session, tenant_id, new):
        raise ValidationFailed("That person is not an active member of this business.", code="not_a_member")


def log_activity(
    session: AsyncSession,
    lead: Lead,
    kind: str,
    actor_id: uuid.UUID | None,
    data: dict[str, Any] | None = None,
) -> LeadActivity:
    activity = LeadActivity(
        tenant_id=lead.tenant_id, lead_id=lead.id, type=kind, data=data or {}, actor_user_id=actor_id
    )
    session.add(activity)
    return activity


def _money(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def set_status(session: AsyncSession, lead: Lead, status: str, actor_id: uuid.UUID) -> None:
    if status == lead.status:
        return
    log_activity(session, lead, "status_changed", actor_id, {"from": lead.status, "to": status})
    lead.status = status
    lead.closed_at = datetime.now(UTC) if status in CLOSED_STATUSES else None


def set_value(
    session: AsyncSession, lead: Lead, value: Decimal | None, currency: str | None, actor_id: uuid.UUID
) -> None:
    if value == lead.value and currency == lead.currency:
        return
    log_activity(
        session,
        lead,
        "value_changed",
        actor_id,
        {
            "from": _money(lead.value),
            "to": _money(value),
            "currency": currency,
            "previous_currency": lead.currency,
        },
    )
    lead.value, lead.currency = value, currency


async def get_lead(
    session: AsyncSession, tenant_id: uuid.UUID, lead_id: uuid.UUID, *, lock: bool = False
) -> Lead:
    lead = await session.get(Lead, lead_id, with_for_update=lock)
    if lead is None or lead.tenant_id != tenant_id:
        raise NotFound("Lead not found.", code="lead_not_found")
    return lead


def phone_digits(contact: Contact) -> str | None:
    """The contact's phone number as digits with the country code, e.g. 919812345678."""
    digits = "".join(ch for ch in (contact.wa_id or contact.phone_e164 or "") if ch.isdigit())
    return digits or None


def _same_text(a: str, b: str) -> bool:
    return " ".join(a.lower().split()) == " ".join(b.lower().split())


async def _lock_identity(session: AsyncSession, tenant_id: uuid.UUID, keys: list[str]) -> None:
    """Serialise lead capture for the same phone number or email in this business, so two
    replies at once (say from two business numbers) cannot both open a lead. Locks are
    taken in a fixed order and released at the end of the transaction."""
    for key in sorted(set(keys)):
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"lead:{tenant_id}:{key}"},
        )


async def find_existing(
    session: AsyncSession, tenant_id: uuid.UUID, contact_id: uuid.UUID, phone: str | None, email: str | None
) -> Lead | None:
    """The lead this customer already has: same contact, phone number or email. An open
    lead wins over a closed one, then the most recently changed."""
    match = [Lead.contact_id == contact_id]
    if phone:
        match.append(Lead.phone == phone)
    if email:
        match.append(func.lower(Lead.email) == email.lower())
    closed = [s.value for s in CLOSED_STATUSES]
    return (
        await session.execute(
            select(Lead)
            .where(Lead.tenant_id == tenant_id, or_(*match))
            .order_by(Lead.status.in_(closed), Lead.updated_at.desc(), Lead.id)
            .limit(1)
            .with_for_update()
        )
    ).scalar_one_or_none()


async def capture_from_ai(
    session: AsyncSession,
    conversation: Conversation,
    *,
    requirement: str,
    name: str = "",
    email: str = "",
    message_id: uuid.UUID | None = None,
) -> tuple[str, Lead]:
    """File what the assistant learned about a customer's interest. One lead per phone
    number or email: if the customer already has one, the requirement is added to it
    (a closed lead is reopened as new); otherwise a lead is opened. Returns
    ("created" | "appended" | "unchanged", lead)."""
    tenant_id = conversation.tenant_id
    contact = await session.get(Contact, conversation.contact_id)
    if contact is None:
        raise NotFound("Contact not found.", code="contact_not_found")
    phone = phone_digits(contact)
    email = email.strip().lower()
    requirement = " ".join(requirement.split())[:500]
    name = " ".join(name.split())[:120]
    await _lock_identity(
        session,
        tenant_id,
        [
            f"contact:{contact.id}",
            *([f"phone:{phone}"] if phone else []),
            *([f"email:{email}"] if email else []),
        ],
    )
    if name and not contact.name:
        contact.name = name
    details: dict[str, Any] = {
        "requirement": requirement,
        "conversation_id": str(conversation.id),
        **({"message_id": str(message_id)} if message_id else {}),
        **({"email": email} if email else {}),
        **({"name": name} if name else {}),
    }
    lead = await find_existing(session, tenant_id, contact.id, phone, email or None)
    if lead is None:
        lead = Lead(
            tenant_id=tenant_id,
            contact_id=contact.id,
            conversation_id=conversation.id,
            title=(requirement or f"Enquiry from {name or contact.profile_name or 'WhatsApp'}")[:200],
            status=LeadStatus.NEW,
            source="whatsapp",
            phone=phone,
            email=email or None,
        )
        session.add(lead)
        await session.flush()
        log_activity(
            session, lead, "created", None, {"status": lead.status, "source": "whatsapp", "by": "ai"}
        )
        if requirement:
            log_activity(session, lead, "requirement", None, details)
        await record(
            session,
            "lead.created",
            tenant_id=tenant_id,
            actor_user_id=None,
            target_type="lead",
            target_id=lead.id,
            details={"by": "ai", "conversation_id": str(conversation.id)},
        )
        return "created", lead

    changed = False
    if phone and not lead.phone:
        lead.phone, changed = phone, True
    if email and not lead.email:
        lead.email, changed = email, True
    if lead.conversation_id is None:
        lead.conversation_id = conversation.id
    if requirement and not await _has_requirement(session, lead, requirement):
        log_activity(session, lead, "requirement", None, details)
        if lead.status in CLOSED_STATUSES:
            # A new request from a customer whose lead was won or lost is new business.
            log_activity(session, lead, "status_changed", None, {"from": lead.status, "to": LeadStatus.NEW})
            lead.status, lead.closed_at = LeadStatus.NEW, None
        changed = True
    if not changed:
        return "unchanged", lead
    lead.updated_at = func.now()
    return "appended", lead


async def _has_requirement(session: AsyncSession, lead: Lead, requirement: str) -> bool:
    """Whether this requirement is already on the lead (the title or a recent entry)."""
    if _same_text(lead.title, requirement):
        return True
    recent = (
        await session.execute(
            select(LeadActivity.data)
            .where(LeadActivity.lead_id == lead.id, LeadActivity.type == "requirement")
            .order_by(LeadActivity.created_at.desc())
            .limit(20)
        )
    ).scalars()
    return any(_same_text(str(d.get("requirement") or ""), requirement) for d in recent)


__all__ = [
    "LeadStatus",
    "capture_from_ai",
    "check_owner",
    "clean_currency",
    "default_currency",
    "find_existing",
    "get_lead",
    "log_activity",
    "phone_digits",
    "set_status",
    "set_value",
]
