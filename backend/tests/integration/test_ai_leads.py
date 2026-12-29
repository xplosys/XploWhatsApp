"""The assistant files sales leads from WhatsApp chats by itself: one lead per phone
number or email, with each new requirement added to the existing lead."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from sqlalchemy import select

from app.db.session import app_transaction
from app.modules.leads.models import Lead, LeadActivity
from tests.conftest import Actor
from tests.integration.test_ai import (  # noqa: F401  (fixtures)
    ai,
    ai_messages,
    clinic,
    config,
    deliver,
    meta,
    models,
    plan_limits,
    setup_assistant,
)
from tests.support.ai import FakeAI
from tests.support.meta import inbound_text

API = "/api/v1"
CUSTOMER = "919812345678"  # the number inbound_text writes from


async def leads(tenant_id: str) -> list[Lead]:
    async with app_transaction(uuid.UUID(tenant_id)) as s:
        rows = list((await s.execute(select(Lead).order_by(Lead.created_at))).scalars())
        for r in rows:
            s.expunge(r)
        return rows


async def activities(tenant_id: str, lead_id: uuid.UUID, kind: str) -> list[dict[str, Any]]:
    async with app_transaction(uuid.UUID(tenant_id)) as s:
        return [
            dict(d)
            for d in (
                await s.execute(
                    select(LeadActivity.data)
                    .where(LeadActivity.lead_id == lead_id, LeadActivity.type == kind)
                    .order_by(LeadActivity.created_at)
                )
            ).scalars()
        ]


async def test_assistant_opens_a_lead_then_adds_to_it(
    clinic: Actor, client: httpx.AsyncClient, ai: FakeAI
) -> None:
    await setup_assistant(clinic, config())
    ai.reply(
        "openai",
        "Thanks Ramesh! Our team will call you about whitening.",
        lead={"requirement": "Wants teeth whitening for two people", "name": "Ramesh Kumar"},
    )
    text = "Hi, I'm Ramesh Kumar. I want teeth whitening for me and my wife, please call me"
    assert (await deliver(client, inbound_text(text)))[1] == "replied"
    prompt = ai.calls("openai")[-1]["instructions"]
    assert "LEADS: set lead.capture to true" in prompt and '"lead": {"capture": false' in prompt

    [lead] = await leads(clinic.tenant_id)
    assert lead.source == "whatsapp" and lead.status == "new" and lead.created_by_user_id is None
    assert lead.title == "Wants teeth whitening for two people"
    assert lead.phone == CUSTOMER and lead.email is None and lead.conversation_id is not None
    [created] = await activities(clinic.tenant_id, lead.id, "created")
    assert created == {"status": "new", "source": "whatsapp", "by": "ai"}
    message = (await ai_messages(clinic.tenant_id))[-1]
    assert message.ai_provenance["lead"] == {"result": "created", "lead_id": str(lead.id)}

    # The lead shows on the Leads page with the contact's phone and the name they gave.
    listed = (await clinic.get(f"{API}/leads")).json()
    assert listed["total"] == 1 and listed["items"][0]["phone"] == CUSTOMER
    assert listed["items"][0]["contact"]["name"] == "Ramesh Kumar"

    # A new requirement from the same number goes on the same lead, with their email.
    ai.reply(
        "openai",
        "Noted, we'll include a check-up too.",
        lead={"requirement": "Also wants a dental check-up", "email": "Ramesh.K@example.com"},
    )
    await deliver(
        client, inbound_text("Also a check-up please. My email is ramesh.k@example.com", wamid="wamid.IN0002")
    )
    [lead] = await leads(clinic.tenant_id)
    assert lead.email == "ramesh.k@example.com"
    requirements = await activities(clinic.tenant_id, lead.id, "requirement")
    assert [r["requirement"] for r in requirements] == [
        "Wants teeth whitening for two people",
        "Also wants a dental check-up",
    ]
    assert (await ai_messages(clinic.tenant_id))[-1].ai_provenance["lead"]["result"] == "appended"

    # Saying the same thing again adds nothing.
    ai.reply("openai", "Sure.", lead={"requirement": "also wants a dental  check-up"})
    await deliver(client, inbound_text("Just confirming the check-up", wamid="wamid.IN0003"))
    assert len(await leads(clinic.tenant_id)) == 1
    assert len(await activities(clinic.tenant_id, lead.id, "requirement")) == 2
    assert (await ai_messages(clinic.tenant_id))[-1].ai_provenance["lead"]["result"] == "unchanged"

    # The same email from another WhatsApp number is the same customer: no second lead.
    ai.reply(
        "openai",
        "Thanks, noted.",
        lead={"requirement": "Wants braces for his son", "email": "ramesh.k@example.com"},
    )
    await deliver(
        client,
        inbound_text(
            "This is Ramesh from my office phone, ramesh.k@example.com. Braces for my son?",
            wamid="wamid.IN0004",
            wa_id="919800000001",
            bsuid="IN.9999999999999999",
            name="Ramesh office",
        ),
    )
    [lead] = await leads(clinic.tenant_id)
    assert lead.phone == CUSTOMER
    requirements = await activities(clinic.tenant_id, lead.id, "requirement")
    assert requirements[-1]["requirement"] == "Wants braces for his son"
    assert requirements[-1]["email"] == "ramesh.k@example.com"

    # A different customer gets their own lead.
    ai.reply("openai", "Happy to help!", lead={"requirement": "Wants a quote for implants"})
    await deliver(
        client,
        inbound_text(
            "How much for implants? Please call",
            wamid="wamid.IN0005",
            wa_id="919811111111",
            bsuid="IN.1111111111111111",
            name="Meera",
        ),
    )
    assert [row.title for row in await leads(clinic.tenant_id)] == [
        "Wants teeth whitening for two people",
        "Wants a quote for implants",
    ]


async def test_existing_lead_from_the_team_is_reused_and_reopened(
    clinic: Actor, client: httpx.AsyncClient, ai: FakeAI
) -> None:
    await setup_assistant(clinic, config())
    ai.reply("openai", "Hello!")
    await deliver(client, inbound_text("Hello"))
    conv = (await clinic.get(f"{API}/conversations")).json()["items"][0]
    r = await clinic.post(
        f"{API}/leads", json={"conversation_id": conv["id"], "title": "Root canal", "status": "won"}
    )
    assert r.status_code == 201, r.text
    assert r.json()["phone"] == CUSTOMER

    ai.reply("openai", "We'll be in touch.", lead={"requirement": "Wants a cleaning appointment next month"})
    await deliver(
        client, inbound_text("I'd like a cleaning next month, please contact me", wamid="wamid.IN0002")
    )
    [lead] = await leads(clinic.tenant_id)
    assert lead.id == uuid.UUID(r.json()["id"]) and lead.status == "new" and lead.closed_at is None
    assert [a["to"] for a in await activities(clinic.tenant_id, lead.id, "status_changed")] == ["new"]
    detail = (await clinic.get(f"{API}/leads/{lead.id}")).json()
    assert "requirement" in [a["type"] for a in detail["activities"]]


async def test_made_up_email_is_dropped_and_handover_still_files_the_lead(
    clinic: Actor, client: httpx.AsyncClient, ai: FakeAI
) -> None:
    await setup_assistant(clinic, config())
    ai.reply(
        "openai",
        "Someone from our team will call you.",
        needs_human=True,
        lead={"requirement": "Wants a call back about veneers", "email": "guess@example.com"},
    )
    assert (await deliver(client, inbound_text("Can someone call me about veneers?")))[1] == "handover"
    [lead] = await leads(clinic.tenant_id)
    assert lead.title == "Wants a call back about veneers" and lead.email is None


async def test_no_leads_when_the_business_turns_it_off(
    clinic: Actor, client: httpx.AsyncClient, ai: FakeAI
) -> None:
    await setup_assistant(clinic, config(lead_capture_enabled=False))
    ai.reply("openai", "Our team will call you.", lead={"requirement": "Wants whitening"})
    assert (await deliver(client, inbound_text("I want whitening, call me")))[1] == "replied"
    assert "Set lead.capture to false." in ai.calls("openai")[-1]["instructions"]
    assert await leads(clinic.tenant_id) == []
    assert "lead" not in ((await ai_messages(clinic.tenant_id))[-1].ai_provenance or {})
