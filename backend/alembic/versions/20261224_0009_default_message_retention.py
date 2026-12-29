"""Messages are kept for 30 days unless a business chooses another period.

Existing businesses without a period get 30 days too, so the next retention sweep
deletes their messages older than that.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-24 14:45:00+00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # tenants has FORCE ROW LEVEL SECURITY: lift it for this one statement so the owner
    # role reaches every business, then put it back.
    op.execute("ALTER TABLE tenants NO FORCE ROW LEVEL SECURITY")
    op.execute("UPDATE tenants SET message_retention_days = 30 WHERE message_retention_days IS NULL")
    op.execute("ALTER TABLE tenants FORCE ROW LEVEL SECURITY")
    op.alter_column("tenants", "message_retention_days", server_default="30")


def downgrade() -> None:
    # Which businesses had no period before cannot be known, so only the default goes.
    op.alter_column("tenants", "message_retention_days", server_default=None)
