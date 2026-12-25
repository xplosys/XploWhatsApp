"""Typed application settings loaded from environment variables.

Every secret is required in production. In development and test, some secrets
(JWT signing key, encryption key) can be generated on the fly so the stack
starts without manual setup; a warning is logged when that happens.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from functools import lru_cache
from typing import Annotated

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class TaskDispatch(StrEnum):
    CELERY = "celery"
    MEMORY = "memory"  # tests: record jobs instead of sending them to the broker


class EmailBackend(StrEnum):
    CONSOLE = "console"
    MEMORY = "memory"
    SMTP = "smtp"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    app_name: str = "XploChat"
    log_level: str = "INFO"
    log_json: bool = True

    # Public URLs
    frontend_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # Database. Three roles: owner (migrations), app (RLS enforced), admin (super admin only).
    database_url: SecretStr = SecretStr("postgresql+asyncpg://xplo_app:xplo_app@localhost:5432/xplowhatsapp")
    database_admin_url: SecretStr = SecretStr(
        "postgresql+asyncpg://xplo_admin:xplo_admin@localhost:5432/xplowhatsapp"
    )
    database_owner_url: SecretStr = SecretStr(
        "postgresql+asyncpg://xplo_owner:xplo_owner@localhost:5432/xplowhatsapp"
    )
    # Superuser URL is only used by the one-shot bootstrap command, never by the app.
    database_superuser_url: SecretStr | None = None
    database_pool_size: int = 10
    database_max_overflow: int = 10

    redis_url: SecretStr = SecretStr("redis://localhost:6379/0")
    celery_broker_url: SecretStr | None = None
    celery_result_backend: SecretStr | None = None

    # Auth
    jwt_private_key_pem: SecretStr | None = None
    jwt_key_id: str = "k1"
    # JSON object {kid: public_pem} of retired keys still accepted for verification.
    jwt_previous_public_keys: SecretStr | None = None
    jwt_issuer: str = "xplowhatsapp"
    jwt_audience: str = "xplowhatsapp-api"
    access_token_ttl_seconds: int = 900
    refresh_token_ttl_seconds: int = 60 * 60 * 24 * 30
    mfa_challenge_ttl_seconds: int = 300
    email_token_ttl_seconds: int = 60 * 60 * 24
    password_reset_ttl_seconds: int = 60 * 60
    invitation_ttl_seconds: int = 60 * 60 * 24 * 7
    refresh_cookie_name: str = "xplo_refresh"
    refresh_cookie_path: str = "/api/v1/auth"
    cookie_secure: bool = True
    cookie_domain: str | None = None
    login_max_failures: int = 5
    login_lockout_seconds: int = 900

    # Envelope encryption key-encryption keys: "v1:<base64 32 bytes>,v2:<...>"
    encryption_keys: SecretStr | None = None
    encryption_active_key_version: str = "v1"

    # Email
    email_backend: EmailBackend = EmailBackend.CONSOLE
    email_from: str = "XploChat <no-reply@xplowhatsapp.com>"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = False

    # Rate limits (requests per minute)
    rate_limit_auth_per_minute: int = 20
    # Every signed-in request, per person.
    rate_limit_default_per_minute: int = 300
    # Webhook deliveries per source address (Meta, Razorpay and Stripe send in bursts).
    rate_limit_webhook_per_minute: int = 3000
    # Proxies whose X-Real-IP header is believed (CIDRs). Any other peer is the client itself,
    # so a caller that reaches the API directly can't pick its own address for rate limits.
    trusted_proxies: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["127.0.0.1/32", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]
    )
    # Strict-Transport-Security on API responses outside development.
    hsts_max_age_seconds: int = 63072000

    # Privacy (DPDP Act 2023 / GDPR)
    business_deletion_grace_days: int = 30
    data_export_ttl_days: int = 7
    data_exports_per_day: int = 3
    webhook_event_retention_days: int = 30

    # Monitoring (docs/DEPLOYMENT_UBUNTU.md). Errors go to Sentry when a DSN is set.
    sentry_dsn: SecretStr | None = None
    sentry_traces_sample_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    # Set by the image build (git commit); tags Sentry events and the /metrics build info.
    app_version: str = "dev"
    # Bearer token Prometheus sends to /metrics. Without one, /metrics answers only in
    # development; in staging and production it is off.
    metrics_token: SecretStr | None = None
    # The worker's metrics port, scraped inside the private network only.
    worker_metrics_port: int = 9808

    # Background jobs
    task_dispatch: TaskDispatch = TaskDispatch.CELERY

    # Meta WhatsApp Cloud API. Every Meta-defined value is configuration, not code:
    # re-check against Meta's changelog when upgrading.
    meta_app_id: str | None = None
    meta_app_secret: SecretStr | None = None
    meta_webhook_verify_token: SecretStr | None = None
    meta_embedded_signup_config_id: str | None = None
    # Embedded Signup flow version sent in FB.login extras ("v4" uses products from the
    # Login for Business configuration; "v5" adds WhatsApp Business app onboarding).
    meta_embedded_signup_version: str = "v4"
    meta_graph_api_version: str = "v25.0"
    meta_graph_base_url: str = "https://graph.facebook.com"
    meta_http_timeout_seconds: float = 15.0
    # Customer-service window for free-form messages, per Meta policy.
    whatsapp_service_window_hours: int = 24
    whatsapp_opt_out_keywords: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["stop", "unsubscribe", "stop all", "opt out", "optout"]
    )
    whatsapp_opt_in_keywords: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["start", "subscribe", "opt in", "unstop"]
    )
    webhook_max_attempts: int = 8
    outbox_max_attempts: int = 8

    # AI providers. Platform keys are XploSys's own and are used only for businesses whose
    # plan allows it (limit "platform_ai_keys"); businesses can always add their own key.
    # Model IDs and prices are data in the model catalogue, never settings or code.
    openai_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    deepseek_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    openai_base_url: str = "https://api.openai.com"
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    deepseek_base_url: str = "https://api.deepseek.com"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    ai_http_timeout_seconds: float = 30.0
    ai_max_output_tokens: int = 2048
    # Attempts per provider before moving to the next one in the fallback chain.
    ai_attempts_per_provider: int = 2
    # Wait this long after an inbound message so a burst of messages gets one reply.
    ai_reply_debounce_seconds: float = 2.0
    ai_history_messages: int = 20
    ai_history_max_chars: int = 12000

    # Object storage: the S3 API only (MinIO in development). The public endpoint is the
    # one browsers can reach, used for short-lived download links.
    s3_endpoint_url: str | None = None
    s3_public_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    s3_bucket: str = "xplowhatsapp-private"
    s3_presign_seconds: int = 300

    # Virus scanning with clamd over TCP. Required outside development.
    clamav_host: str | None = None
    clamav_port: int = 3310
    clamav_timeout_seconds: float = 60.0

    # Knowledge base. Plan limits (documents, storage) come from the subscription plan.
    knowledge_max_file_mb: int = 20
    knowledge_max_extracted_chars: int = 2_000_000
    knowledge_max_chunks_per_document: int = 3000
    knowledge_chunk_tokens: int = 600
    knowledge_chunk_overlap_tokens: int = 80
    knowledge_embedding_batch: int = 96
    knowledge_url_timeout_seconds: float = 15.0
    knowledge_url_max_mb: int = 5
    knowledge_url_max_redirects: int = 3
    # Only for local testing against a server on this machine. Never in production.
    knowledge_url_allow_private: bool = False

    # Billing. Prices are data in the plan catalogue (Super Admin), never settings or code.
    # Razorpay serves INR; Stripe serves the other currencies (ADR-012).
    razorpay_key_id: str | None = None
    razorpay_key_secret: SecretStr | None = None
    razorpay_webhook_secret: SecretStr | None = None
    razorpay_base_url: str = "https://api.razorpay.com"
    # Razorpay subscriptions need a fixed number of billing cycles.
    razorpay_monthly_cycles: int = 120
    razorpay_yearly_cycles: int = 10
    stripe_secret_key: SecretStr | None = None
    stripe_webhook_secret: SecretStr | None = None
    stripe_base_url: str = "https://api.stripe.com"
    # Pin the Stripe API version once the account is set up; unset uses the account default.
    stripe_api_version: str | None = None
    stripe_webhook_tolerance_seconds: int = 300
    billing_http_timeout_seconds: float = 20.0
    # Days a business keeps its plan after a failed renewal while the gateway retries.
    billing_grace_days: int = 7
    billing_trial_reminder_days: int = 3
    # The seller on tax invoices. GST is charged on INR prices only when a GSTIN is set;
    # sales outside India are exports of services (zero-rated under a Letter of Undertaking).
    seller_legal_name: str = "Xplosys"
    seller_address: str | None = None
    seller_state_code: str | None = None  # two-digit GST state code, e.g. 27 for Maharashtra
    seller_gstin: str | None = None
    seller_lut_number: str | None = None
    gst_rate_percent: Decimal = Decimal("18")
    # SAC code printed on invoices; confirm the right code with your accountant.
    invoice_sac_code: str | None = None
    invoice_prefix: str = "XW"

    @field_validator(
        "cors_allowed_origins",
        "whatsapp_opt_out_keywords",
        "whatsapp_opt_in_keywords",
        "trusted_proxies",
        mode="before",
    )
    @classmethod
    def _split_csv(cls, value: object) -> object:
        if isinstance(value, str):
            return [v.strip() for v in value.split(",") if v.strip()]
        return value

    @property
    def meta_embedded_signup_enabled(self) -> bool:
        return bool(self.meta_app_id and self.meta_app_secret and self.meta_embedded_signup_config_id)

    @property
    def is_production_like(self) -> bool:
        return self.environment in (Environment.STAGING, Environment.PRODUCTION)

    @model_validator(mode="after")
    def _require_secrets_in_production(self) -> Settings:
        if self.is_production_like:
            missing = [
                name for name in ("jwt_private_key_pem", "encryption_keys") if getattr(self, name) is None
            ]
            if missing:
                raise ValueError(f"Missing required settings in {self.environment}: {', '.join(missing)}")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true outside development")
            if not self.clamav_host:
                raise ValueError("CLAMAV_HOST is required outside development: uploads must be scanned")
            if self.knowledge_url_allow_private:
                raise ValueError("KNOWLEDGE_URL_ALLOW_PRIVATE must be false outside development")
            if self.email_backend != EmailBackend.SMTP:
                raise ValueError("EMAIL_BACKEND must be smtp outside development")
            if self.task_dispatch != TaskDispatch.CELERY:
                raise ValueError("TASK_DISPATCH must be celery outside development")
        return self

    @property
    def broker_url(self) -> str:
        return (self.celery_broker_url or self.redis_url).get_secret_value()

    @property
    def result_backend(self) -> str:
        return (self.celery_result_backend or self.redis_url).get_secret_value()


@lru_cache
def get_settings() -> Settings:
    return Settings()
