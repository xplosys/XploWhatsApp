"""Operational commands: python -m app.cli <command>."""

from __future__ import annotations

import asyncio
import getpass
from typing import Any

import typer
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security.crypto import generate_kek
from app.core.security.jwt import generate_private_key_pem
from app.core.security.passwords import hash_password, validate_password_strength

cli = typer.Typer(help="XploChat operations", no_args_is_help=True)

# Plan limits are data. Prices and paid plans are configured in Phase 7.
DEFAULT_PLANS = [
    {
        "code": "trial",
        "name": "Free trial",
        "description": "14-day trial with core features.",
        "trial_days": 14,
        "is_public": False,
        "sort_order": 0,
        "features": [
            "1 WhatsApp number",
            "AI replies from your own documents",
            "Shared inbox and lead capture",
        ],
        "limits": {
            "max_users": 3,
            "max_whatsapp_numbers": 1,
            "max_knowledge_documents": 20,
            "max_storage_mb": 200,
            "monthly_ai_messages": 500,
            # 1 = may use XploSys's own AI keys (if the server has them); 0 = own keys only.
            "platform_ai_keys": 1,
        },
    },
    {
        # A free plan with no end date, for demos and pilots. Not on the public price
        # list: a Super Admin gives it to a business (admin console or `give-free-plan`).
        "code": "demo",
        "name": "Free demo",
        "description": "Free plan with no end date, for demos and pilots.",
        "trial_days": 0,
        "is_public": False,
        "sort_order": 1,
        "features": [
            "Up to 2 WhatsApp numbers",
            "AI replies from your own documents",
            "Shared inbox, leads and appointments",
        ],
        "limits": {
            "max_users": 5,
            "max_whatsapp_numbers": 2,
            "max_knowledge_documents": 50,
            "max_storage_mb": 500,
            "monthly_ai_messages": 2000,
            "platform_ai_keys": 1,
        },
    },
]


@cli.command("bootstrap-db")
def bootstrap_db() -> None:
    """Create roles, extensions and default privileges (needs DATABASE_SUPERUSER_URL)."""
    from app.db.bootstrap import bootstrap_database

    asyncio.run(bootstrap_database(get_settings()))
    typer.echo("Database bootstrap complete.")


async def _seed_plans() -> int:
    from app.db.session import admin_transaction
    from app.modules.billing.models import SubscriptionPlan

    created = 0
    async with admin_transaction() as session:
        for plan in DEFAULT_PLANS:
            exists = await session.scalar(
                select(SubscriptionPlan).where(SubscriptionPlan.code == plan["code"])
            )
            if exists is None:
                session.add(SubscriptionPlan(**plan))
                created += 1
            else:
                # New limit keys reach existing plans; values already set are kept.
                limits: dict[str, Any] = plan["limits"]  # type: ignore[assignment]
                missing = {k: v for k, v in limits.items() if k not in exists.limits}
                if missing:
                    exists.limits = {**exists.limits, **missing}
    return created


@cli.command("seed")
def seed() -> None:
    """Insert default subscription plans if missing (idempotent)."""
    typer.echo(f"Plans created: {asyncio.run(_seed_plans())}")


async def _create_super_admin(email: str, full_name: str, password: str) -> None:
    from datetime import UTC, datetime

    from app.db.session import admin_transaction
    from app.modules.auth.models import User

    async with admin_transaction() as session:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            session.add(
                User(
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(password),
                    is_super_admin=True,
                    email_verified_at=datetime.now(UTC),
                )
            )
        else:
            user.is_super_admin = True


@cli.command("create-super-admin")
def create_super_admin(email: str, full_name: str = "Platform Admin") -> None:
    """Create (or promote) a Super Admin. They must enable MFA before using the admin console."""
    password = getpass.getpass("Password: ")
    problems = validate_password_strength(password, email)
    if problems:
        raise typer.BadParameter(" ".join(problems))
    if password != getpass.getpass("Repeat password: "):
        raise typer.BadParameter("Passwords do not match.")
    asyncio.run(_create_super_admin(email, full_name, password))
    typer.echo(f"Super Admin ready: {email}. Sign in and enable two-factor authentication.")


async def _give_free_plan(owner_email: str, plan_code: str) -> str:
    from app.db.session import admin_transaction
    from app.modules.auth.models import User
    from app.modules.billing import service as billing
    from app.modules.tenants.models import Tenant, TenantMembership, TenantRole

    await _seed_plans()  # the free plan exists even if `seed` was run before it was added
    async with admin_transaction() as session:
        user = await session.scalar(select(User).where(User.email == owner_email))
        if user is None:
            raise typer.BadParameter(f"No user {owner_email}.")
        tenants = list(
            await session.scalars(
                select(Tenant)
                .join(TenantMembership, TenantMembership.tenant_id == Tenant.id)
                .where(
                    TenantMembership.user_id == user.id,
                    TenantMembership.role == TenantRole.OWNER,
                    Tenant.deleted_at.is_(None),
                )
            )
        )
        if len(tenants) != 1:
            raise typer.BadParameter(f"{owner_email} owns {len(tenants)} businesses; expected exactly one.")
        await billing.give_free_plan(session, tenants[0].id, plan_code)
        return tenants[0].name


@cli.command("give-free-plan")
def give_free_plan(owner_email: str, plan_code: str = "demo") -> None:
    """Put the business this person owns on a free plan with no end date (default: the
    "demo" plan), so the AI assistant keeps replying. Run `seed` first."""
    name = asyncio.run(_give_free_plan(owner_email, plan_code))
    typer.echo(f"{name} is now on the free '{plan_code}' plan. It has no end date.")


@cli.command("ensure-bucket")
def ensure_bucket_command() -> None:
    """Create the private knowledge bucket if it doesn't exist (needs S3_* settings)."""
    from app.modules.storage import s3

    if not s3.storage_configured():
        typer.echo("File storage is not configured (S3_*); skipping.")
        return
    created = asyncio.run(s3.ensure_bucket())
    typer.echo(f"Bucket {get_settings().s3_bucket} {'created' if created else 'already exists'}.")


@cli.command("generate-secrets")
def generate_secrets() -> None:
    """Print fresh values for JWT_PRIVATE_KEY_PEM and ENCRYPTION_KEYS (for .env)."""
    pem = generate_private_key_pem().strip().replace("\n", "\\n")
    typer.echo(f'JWT_PRIVATE_KEY_PEM="{pem}"')
    typer.echo(f"ENCRYPTION_KEYS=v1:{generate_kek()}")
    typer.echo("ENCRYPTION_ACTIVE_KEY_VERSION=v1")


async def _connect_test_number(
    owner_email: str,
    waba_id: str,
    phone_number_id: str,
    token: str,
    *,
    review_test_number: bool = False,
    own_number: bool = False,
    register: bool = False,
    via: str = "cli_test_number",
) -> str:
    from app.db.session import admin_transaction, app_transaction
    from app.modules.audit.service import record
    from app.modules.auth.models import User
    from app.modules.tenants.models import TenantMembership, TenantRole
    from app.modules.whatsapp import service
    from app.modules.whatsapp.graph import GraphClient

    async with admin_transaction() as session:
        user = await session.scalar(select(User).where(User.email == owner_email))
        if user is None:
            raise typer.BadParameter(f"No user {owner_email}.")
        tenants = list(
            await session.scalars(
                select(TenantMembership.tenant_id).where(
                    TenantMembership.user_id == user.id, TenantMembership.role == TenantRole.OWNER
                )
            )
        )
        if len(tenants) != 1:
            raise typer.BadParameter(f"{owner_email} owns {len(tenants)} businesses; expected exactly one.")
        tenant_id, user_id = tenants[0], user.id

    async with app_transaction(tenant_id, user_id) as session, GraphClient() as graph:
        account = await service.connect_with_token(
            session,
            tenant_id,
            user_id,
            graph,
            token,
            waba_id,
            phone_number_id,
            register=register,
            review_test_number=review_test_number,
            own_number=own_number,
        )
        await record(
            session,
            "whatsapp.connected",
            tenant_id=tenant_id,
            actor_user_id=user_id,
            target_type="whatsapp_account",
            target_id=account.id,
            details={"waba_id": waba_id, "phone_number_id": phone_number_id, "via": via},
        )
        return account.name or waba_id


@cli.command("connect-test-number")
def connect_test_number(owner_email: str, waba_id: str, phone_number_id: str) -> None:
    """Development only: connect Meta's test number (App Dashboard -> WhatsApp -> API
    Setup) to the business this person owns, without Embedded Signup. Asks for an
    access token from the same page. Refused outside development."""
    if get_settings().is_production_like:
        raise typer.BadParameter("Only Embedded Signup can connect accounts outside development.")
    token = getpass.getpass("Access token (from API Setup): ").strip()
    if not token:
        raise typer.BadParameter("No token given.")
    name = asyncio.run(_connect_test_number(owner_email, waba_id, phone_number_id, token))
    typer.echo(f"Connected {name}. Automatic replies use it as soon as the assistant is on.")


# Meta's built-in test number (App Dashboard -> WhatsApp -> API Setup). Only these ids are
# accepted by connect-review-test-number, so it can never attach a real business number.
REVIEW_TEST_WABA_ID = "972389562058196"
REVIEW_TEST_PHONE_NUMBER_ID = "1378877938650517"
REVIEW_BUSINESS_NAME = "XploChat Review Test"


async def review_owner_business(owner_email: str) -> str:
    """Return the business name of the owner's single workspace, or raise BadParameter."""
    from app.db.session import admin_transaction
    from app.modules.auth.models import User
    from app.modules.tenants.models import Tenant, TenantMembership, TenantRole

    async with admin_transaction() as session:
        user = await session.scalar(select(User).where(User.email == owner_email))
        if user is None:
            raise typer.BadParameter(f"No user {owner_email}.")
        names = list(
            await session.scalars(
                select(Tenant.name)
                .join(TenantMembership, TenantMembership.tenant_id == Tenant.id)
                .where(TenantMembership.user_id == user.id, TenantMembership.role == TenantRole.OWNER)
            )
        )
    if len(names) != 1:
        raise typer.BadParameter(f"{owner_email} owns {len(names)} businesses; expected exactly one.")
    return names[0]


@cli.command("connect-review-test-number")
def connect_review_test_number(owner_email: str) -> None:
    """Works on the live server: connect Meta's test number to the reviewer's test business,
    so Meta's App Review reviewer can send and receive messages. Only Meta's test number
    and only a business named "XploChat Review Test" are accepted. The token is typed
    at the prompt and never printed or logged."""
    token = getpass.getpass("Access token (from API Setup, never shown again): ").strip()
    if not token:
        raise typer.BadParameter("No token given.")
    # One event loop for both steps: the database pool belongs to the loop that first used
    # it, so a second asyncio.run() fails with "attached to a different loop".
    name = asyncio.run(connect_review_test_number_async(owner_email, token))
    typer.echo(f"Connected {name}. The reviewer can now send and receive test messages.")


async def connect_review_test_number_async(owner_email: str, token: str) -> str:
    """Check the owner's business is the review business, then connect Meta's test number."""
    if await review_owner_business(owner_email) != REVIEW_BUSINESS_NAME:
        raise typer.BadParameter(f'{owner_email} does not own a business named "{REVIEW_BUSINESS_NAME}".')
    return await _connect_test_number(
        owner_email, REVIEW_TEST_WABA_ID, REVIEW_TEST_PHONE_NUMBER_ID, token, review_test_number=True
    )


def phone_digits(value: str | None) -> str:
    return "".join(ch for ch in (value or "") if ch.isdigit())


async def find_own_number(token: str, phone: str, waba_id: str | None = None) -> tuple[str, str, bool]:
    """Find `phone` among the WhatsApp accounts this token was granted.

    Returns (waba_id, phone_number_id, register). Meta often lists no account IDs in a
    system user token (its access then covers every assigned account), so `waba_id` names
    the account to look in when the token names none. Exactly one number must match.
    `register` is False for a number already on the Cloud API, so its existing
    two-step PIN is left alone."""
    from app.modules.whatsapp.graph import GraphClient, GraphError

    want = phone_digits(phone)
    if len(want) < 8:
        raise typer.BadParameter("Give the full number with country code, for example +919122206144.")
    async with GraphClient() as graph:
        try:
            info = await graph.debug_token(token)
        except GraphError as exc:
            raise typer.BadParameter(f"Meta could not check the token: {exc.message}") from exc
        if not info.is_valid:
            raise typer.BadParameter("Meta says this token is not valid.")
        granted = sorted(info.targets_for("whatsapp_business_management"))
        if waba_id:
            if granted and waba_id not in granted:
                raise typer.BadParameter(f"The token does not cover WhatsApp account {waba_id}.")
            granted = [waba_id]
        if not granted:
            raise typer.BadParameter(
                "The token does not list any WhatsApp account. Run again with --waba-id "
                "<WhatsApp account ID> (WhatsApp Manager shows it), or assign the WhatsApp "
                "account to the system user and create a new token."
            )
        matches: list[tuple[str, dict[str, Any]]] = []
        for wid in granted:
            try:
                numbers = await graph.list_phone_numbers(token, wid)
            except GraphError as exc:
                raise typer.BadParameter(f"Meta refused to list numbers of {wid}: {exc.message}") from exc
            matches += [(wid, n) for n in numbers if phone_digits(n.get("display_phone_number")) == want]
        if len(matches) != 1:
            raise typer.BadParameter(
                f"{phone} is not in the WhatsApp accounts this token can use ({', '.join(granted)})."
                if not matches
                else f"{phone} appears {len(matches)} times; expected once."
            )
        found_waba_id, number = matches[0]
        phone_number_id = str(number["id"])
        try:
            on_business_app = await graph.is_on_business_app(token, phone_number_id)
        except GraphError:
            on_business_app = False
    # A Business app (coexistence) number goes through the sign-up path, which detects it
    # and never calls /register. A number not yet on the Cloud API needs registering.
    register = on_business_app or number.get("platform_type") != "CLOUD_API"
    return found_waba_id, phone_number_id, register


@cli.command("connect-own-number")
def connect_own_number(
    owner_email: str,
    phone: str,
    waba_id: str | None = typer.Option(
        None, "--waba-id", help="WhatsApp account ID to look in, for tokens that name no account."
    ),
) -> None:
    """Works on the live server: connect a number you already run on the WhatsApp Cloud
    API (it shows as Connected in WhatsApp Manager) to the business this person owns,
    when Embedded Signup will not offer it. The token is a system user token for this
    Meta app with the WhatsApp account assigned; it is typed at the prompt and never
    printed or logged. Only that exact number is connected."""
    token = getpass.getpass("System user access token (never shown again): ").strip()
    if not token:
        raise typer.BadParameter("No token given.")
    name = asyncio.run(connect_own_number_async(owner_email, phone, token, waba_id))
    typer.echo(f"Connected {phone} ({name}). Automatic replies use it as soon as the assistant is on.")


async def connect_own_number_async(
    owner_email: str, phone: str, token: str, waba_id: str | None = None
) -> str:
    """Find the number with the token, then connect it to the owner's single business."""
    waba_id, phone_number_id, register = await find_own_number(token, phone, waba_id)
    return await _connect_test_number(
        owner_email,
        waba_id,
        phone_number_id,
        token,
        own_number=True,
        register=register,
        via="cli_own_number",
    )


if __name__ == "__main__":
    cli()


# ---- key rotation (docs/SECURITY.md, "Rotating keys") --------------------------------


@cli.command("rotate-jwt-key")
def rotate_jwt_key_command() -> None:
    """Print a new token-signing key. The current key keeps verifying tokens already issued."""
    from app.core.security.rotation import rotate_jwt_key

    settings = get_settings()
    current = settings.jwt_private_key_pem.get_secret_value() if settings.jwt_private_key_pem else None
    values = rotate_jwt_key(settings.jwt_key_id, current)
    typer.echo("# Replace these three lines in .env, then restart the API and worker.")
    for name, value in values.items():
        typer.echo(f"{name}='{value}'")


@cli.command("new-encryption-key")
def new_encryption_key_command() -> None:
    """Print ENCRYPTION_KEYS with a new active key added. Then restart and run rewrap-secrets."""
    from app.core.security.rotation import add_encryption_key

    settings = get_settings()
    existing = settings.encryption_keys.get_secret_value() if settings.encryption_keys else None
    values = add_encryption_key(existing)
    typer.echo("# Replace these two lines in .env, restart the API and worker, then run rewrap-secrets.")
    for name, value in values.items():
        typer.echo(f"{name}={value}")


@cli.command("rewrap-secrets")
def rewrap_secrets_command(
    dry_run: bool = typer.Option(False, "--dry-run", help="Report what would change and change nothing."),
) -> None:
    """Re-encrypt every stored secret under the active encryption key."""
    from app.core.security.rotation import rewrap_secrets

    report = asyncio.run(rewrap_secrets(dry_run=dry_run))
    typer.echo(f"Active key: {report.active_version}{' (dry run, nothing saved)' if dry_run else ''}")
    for name in sorted(set(report.rewrapped) | set(report.already_current)):
        typer.echo(
            f"  {name}: {report.rewrapped.get(name, 0)} re-encrypted, "
            f"{report.already_current.get(name, 0)} already current"
        )
    if not report.ok:
        for name, ids in report.failed.items():
            if ids:
                typer.echo(f"  {name}: could not decrypt {len(ids)}: {', '.join(ids[:10])}", err=True)
        typer.echo("Nothing was saved. Keep every old key in ENCRYPTION_KEYS and investigate.", err=True)
        raise typer.Exit(code=1)
    if not dry_run:
        typer.echo("Done. Old key versions can be removed from ENCRYPTION_KEYS after a backup cycle.")
