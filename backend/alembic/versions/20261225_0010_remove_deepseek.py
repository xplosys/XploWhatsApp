"""DeepSeek is no longer an AI provider.

Only the allowed-provider rule changes. No rows are deleted: if any DeepSeek rows
existed the new rule would fail to apply, and the deploy stops with nothing changed.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-25 05:30:00+00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = ("ai_models", "ai_provider_configs")


def _set_providers(providers: str) -> None:
    for table in TABLES:
        name = op.f(f"ck_{table}_provider_valid")
        op.drop_constraint(name, table, type_="check")
        op.create_check_constraint(name, table, f"provider IN {providers}")


def upgrade() -> None:
    _set_providers("('gemini', 'openai')")


def downgrade() -> None:
    _set_providers("('gemini', 'openai', 'deepseek')")
