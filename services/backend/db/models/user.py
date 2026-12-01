import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.db.models.base import Base, IDMixinUUID, TimestampMixin


class User(IDMixinUUID, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(nullable=False)

    full_name: Mapped[str] = mapped_column(nullable=False)
    company_name: Mapped[str | None] = mapped_column()
    phone: Mapped[str | None] = mapped_column(
        String(50), unique=True, nullable=True
    )

    contact_email: Mapped[str | None] = mapped_column()
    business_info: Mapped[str | None] = mapped_column(Text)
    # the buyer's own text of the reminder to silent suppliers, one for
    # all requests; None means the default (utils/reminder.py)
    reminder_text: Mapped[str | None] = mapped_column(Text)

    mail_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("mail_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    is_admin: Mapped[bool] = mapped_column(default=False)
    agree_terms: Mapped[bool] = mapped_column(default=True)
    agree_marketing: Mapped[bool] = mapped_column(default=False)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    terms_version: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )
    privacy_version: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )
    consent_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    consent_user_agent: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    marketing_consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    marketing_consent_version: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )
    consent_revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ref_by: Mapped[str | None] = mapped_column(String(150), nullable=True)
    referral_invitation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("registration_referrals.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    failed_login_attempts: Mapped[int] = mapped_column(
        default=0, nullable=False
    )
    lockout_level: Mapped[int] = mapped_column(default=0, nullable=False)
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    mail_account: Mapped["MailAccount | None"] = relationship(  # noqa: F821
        "MailAccount",
        foreign_keys=[mail_account_id],
        back_populates="assigned_users",
        lazy="selectin",
    )
    created_mail_accounts: Mapped[list["MailAccount"]] = relationship(  # noqa: F821
        "MailAccount",
        foreign_keys="MailAccount.created_by_user_id",
        back_populates="created_by_user",
    )

    requests: Mapped[list["Request"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="user", uselist=True, lazy="selectin"
    )
    blacklisted_domains: Mapped[list["BlacklistedDomain"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="added_by_user"
    )
    subscription: Mapped["Subscription"] = relationship(  # noqa: F821 # type: ignore
        back_populates="user", uselist=False, lazy="selectin"
    )
    billing_profile: Mapped["SubscriptionBillingProfile | None"] = (  # noqa: F821
        relationship(  # type: ignore
            "SubscriptionBillingProfile",
            back_populates="user",
            uselist=False,
            lazy="selectin",
        )
    )
    billing_documents: Mapped[list["SubscriptionBillingDocument"]] = (  # noqa: F821
        relationship(  # type: ignore
            "SubscriptionBillingDocument",
            back_populates="user",
            uselist=True,
            lazy="selectin",
        )
    )

    added_suppliers: Mapped[list["Supplier"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="added_by_user"
    )
    email_templates: Mapped[list["EmailTemplate"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="user",
    )
    supplier_bookmark_lists: Mapped[list["SupplierBookmarkList"]] = (  # noqa: F821
        relationship(
            back_populates="user",
        )
    )
    frontend_error_logs: Mapped[list["FrontendErrorLog"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="user",
    )
    idea_suggestions: Mapped[list["IdeaSuggestion"]] = relationship(  # noqa: F821 # type: ignore
        back_populates="user",
    )
    created_news: Mapped[list["News"]] = relationship(  # noqa: F821
        "News",
        foreign_keys="News.created_by_admin_id",
        back_populates="created_by_admin",
    )
    news_reads: Mapped[list["NewsRead"]] = relationship(  # noqa: F821
        "NewsRead",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    referral_invitation: Mapped["ReferralInvitation | None"] = relationship(  # noqa: F821
        "ReferralInvitation",
        foreign_keys=[referral_invitation_id],
        lazy="selectin",
    )
