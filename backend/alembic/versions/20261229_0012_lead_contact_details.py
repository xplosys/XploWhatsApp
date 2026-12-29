"""Leads keep the customer's phone number and email, so the assistant can find an
existing lead instead of opening a duplicate. Existing leads get the phone number of
their contact.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-29 09:00:00+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("phone", sa.String(32), nullable=True))
    op.add_column("leads", sa.Column("email", sa.String(254), nullable=True))
    # leads and contacts have FORCE ROW LEVEL SECURITY: lift it for this one statement
    # so the owner role reaches every business, then put it back.
    op.execute("ALTER TABLE leads NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE contacts NO FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        UPDATE leads SET phone = NULLIF(regexp_replace(COALESCE(c.wa_id, c.phone_e164, ''), '\\D', '', 'g'), '')
        FROM contacts c
        WHERE c.tenant_id = leads.tenant_id AND c.id = leads.contact_id
        """
    )
    op.execute("ALTER TABLE contacts FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE leads FORCE ROW LEVEL SECURITY")
    op.create_index(
        "ix_leads_tenant_phone",
        "leads",
        ["tenant_id", "phone"],
        postgresql_where=sa.text("phone IS NOT NULL"),
    )
    op.create_index(
        "ix_leads_tenant_email",
        "leads",
        ["tenant_id", "email"],
        postgresql_where=sa.text("email IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_leads_tenant_email", table_name="leads")
    op.drop_index("ix_leads_tenant_phone", table_name="leads")
    op.drop_column("leads", "email")
    op.drop_column("leads", "phone")
