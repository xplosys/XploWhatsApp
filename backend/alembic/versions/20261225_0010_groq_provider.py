"""Groq becomes a chat provider: the provider check constraints allow 'groq'.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-25 10:00:00+00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD = "provider IN ('gemini', 'openai', 'deepseek')"
NEW = "provider IN ('gemini', 'openai', 'deepseek', 'groq')"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_ai_models_provider_valid"), "ai_models", type_="check")
    op.create_check_constraint(op.f("ck_ai_models_provider_valid"), "ai_models", NEW)
    op.drop_constraint(op.f("ck_ai_provider_configs_provider_valid"), "ai_provider_configs", type_="check")
    op.create_check_constraint(op.f("ck_ai_provider_configs_provider_valid"), "ai_provider_configs", NEW)


def downgrade() -> None:
    op.execute("DELETE FROM ai_models WHERE provider = 'groq'")
    op.execute("DELETE FROM ai_provider_configs WHERE provider = 'groq'")
    op.drop_constraint(op.f("ck_ai_provider_configs_provider_valid"), "ai_provider_configs", type_="check")
    op.create_check_constraint(op.f("ck_ai_provider_configs_provider_valid"), "ai_provider_configs", OLD)
    op.drop_constraint(op.f("ck_ai_models_provider_valid"), "ai_models", type_="check")
    op.create_check_constraint(op.f("ck_ai_models_provider_valid"), "ai_models", OLD)
