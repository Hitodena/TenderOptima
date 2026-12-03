import uuid
from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from backend import ENV_FILE

ALLOWED_CONTENT_TYPES: set[str] = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "image/jpeg",
    "image/png",
    "image/webp",
    "text/plain",
}


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class AppEnvironment(StrEnum):
    DEV = "dev"
    PROD = "prod"


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Redis
    redis_host: str
    redis_port: int
    redis_password: str

    # PostgreSQL
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int

    # Logging
    log_level: LogLevel

    # Environment
    app_environment: AppEnvironment

    # Auth
    secret_key: str
    alghoritm: str
    admin_alert_email: str = ""
    system_mail_account_id: uuid.UUID | None = None
    # the shared TenderOptima mailbox every new user sends from until they
    # connect their own; unset → the system mailbox (owner 2026-12-02)
    default_user_mail_account_id: uuid.UUID | None = None

    # Parser
    parser_url: str

    # OpenAI
    openai_api_key: str
    openai_model: str
    openai_model_tz: str = ""
    openai_model_kp: str = ""
    openai_model_tz_create: str = ""
    # supplier relevance after a search: a cheap model without reasoning is
    # enough (owner 2026-12-03); unset → ``openai_model``
    openai_model_relevance: str = ""
    # the model check after a search is off: too expensive (owner 2026-12-03);
    # RELEVANCE_ENABLED=true turns it back on
    relevance_enabled: bool = False
    openai_base_url: str

    def openai_model_for_tz(self) -> str:
        """TZ extraction model; falls back to ``openai_model`` when unset."""
        tz = self.openai_model_tz.strip()
        return tz if tz else self.openai_model

    def openai_model_for_kp(self) -> str:
        """KP analysis model; falls back to ``openai_model`` when unset."""
        kp = self.openai_model_kp.strip()
        return kp if kp else self.openai_model

    def openai_model_for_tz_create(self) -> str:
        """TZ creation wizard model; falls back to the TZ extraction model."""
        tz_create = self.openai_model_tz_create.strip()
        return tz_create if tz_create else self.openai_model_for_tz()

    def openai_model_for_relevance(self) -> str:
        """Supplier relevance model; falls back to ``openai_model``."""
        rel = self.openai_model_relevance.strip()
        return rel if rel else self.openai_model

    # Upload
    upload_dir: str = "/app/uploads"
    max_upload_files: int = 2
    max_upload_size: int = 20 * 1024 * 1024
    # all files of one letter together: bigger letters bounce at many mailboxes
    max_letter_attachments_size: int = 25 * 1024 * 1024
    max_tz_upload_size: int = 100 * 1024 * 1024
    max_idea_upload_files: int = 10
    max_idea_upload_size: int = 5 * 1024 * 1024

    # TZ analysis: read the points of a .docx straight from the Word file
    # (numbering as in the document) instead of asking the model; false
    # goes back to model-based extraction for every file type.
    tz_docx_structure_enabled: bool = True

    # KP comparison: compare each piece of equipment in the TZ only with the
    # parts of the offer that describe it (services/kp_compare); false keeps
    # the earlier digest-and-recall pipeline.
    kp_compare_v2_enabled: bool = True
    # parallel model calls of one comparison
    kp_compare_concurrency: int = 6
    # let the model reason before each verdict (slower and dearer)
    kp_compare_reasoning: bool = True
    # model answers are cached in Redis (db below) for this many seconds, so
    # the same TZ and offer get the same verdicts; 0 switches the cache off
    llm_cache_ttl_seconds: int = 7 * 24 * 3600
    llm_cache_redis_db: int = 2

    # TZ creation wizard (Module 3)
    tz_creation_max_messages_per_session: int = 40

    # BILLING_ISSUER_* — получатель услуг в счёте-фактуре (из env)
    billing_issuer_organization_form: str = (
        "Республиканское унитарное предприятие"
    )
    billing_issuer_name: str = "«Национальный центр поддержки экспорта»"
    billing_issuer_country: str = "Беларусь"
    billing_issuer_inn: str = "101223447"
    billing_issuer_ogrn: str = "37445139"
    billing_issuer_address: str = "220030, г. Минск, пл. Свободы, 17-1, к.1003"
    billing_issuer_settlement_account: str = "BY58AKBB30120000044725100000"
    billing_issuer_bank_name: str = "ЦБУ № 510 ОАО «АСБ Беларусбанк» г. Минск"
    billing_issuer_bik: str = "AKBBBY2X"
    billing_issuer_correspondent_account: str = ""

    # bePaid (online subscription payments)
    bepaid_shop_id: str = ""
    bepaid_secret_key: str = ""
    bepaid_shop_public_rsa_key: str = ""
    bepaid_checkout_url: str = "https://checkout.bepaid.by"
    bepaid_api_url: str = "https://api.bepaid.by"
    bepaid_test: bool = True
    bepaid_erip_service_no: str = ""
    bepaid_epos_service_no: str = ""
    bepaid_method_card: str = "credit_card"
    bepaid_method_sbp: str = "sbp"
    bepaid_method_epos: str = "epos"
    bepaid_method_erip: str = "erip"
    frontend_base_url: str = "http://localhost:3000"
    api_public_base_url: str = "http://localhost:8000"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]
    cors_allow_credentials: bool = True
    cors_allow_methods: str = "*"
    cors_allow_headers: str = "*"

    def bepaid_configured(self) -> bool:
        """True when shop credentials required for checkout are set."""
        return bool(
            self.bepaid_shop_id.strip() and self.bepaid_secret_key.strip()
        )

    def build_db_url(self) -> str:
        """Build SQLAlchemy URL scheme

        Returns:
                str: URL scheme
        """
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"


class ProdConfig(Config):
    debug: bool = False


class DevConfig(Config):
    debug: bool = True


@lru_cache
def get_config() -> Config:
    env = Config().app_environment  # type: ignore
    if env == AppEnvironment.PROD:
        return ProdConfig()  # type: ignore
    return DevConfig()  # type: ignore
