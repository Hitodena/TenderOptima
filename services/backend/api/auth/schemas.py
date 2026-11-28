import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.api.subscriptions.schemas import SubscriptionResponse
from backend.utils.reminder import (
    DEFAULT_REMINDER_TEXT,
    REMINDER_TEXT_MAX_LENGTH,
)


class RegisterCreate(BaseModel):
    """User registration payload."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        from_attributes=True,
    )

    email: Annotated[
        EmailStr,
        Field(
            description="Valid email address used as unique user identifier",
            examples=["user@example.com"],
        ),
    ]
    password: Annotated[
        str,
        Field(
            description="Plain-text password (will be hashed server-side)",
            min_length=8,
            max_length=128,
            examples=["SecurePass123!"],
        ),
    ]
    full_name: Annotated[
        str,
        Field(
            default=None,
            description="Optional full legal name of the user",
            min_length=2,
            max_length=100,
            examples=["John Doe"],
        ),
    ]
    company_name: Annotated[
        str | None,
        Field(
            default=None,
            description="Optional company or organization name",
            min_length=2,
            max_length=150,
            examples=["Acme Corp"],
        ),
    ]
    phone: Annotated[
        str,
        Field(
            description="Phone number with country code, E.164 format",
            pattern=r"^\+[1-9]\d{7,14}$",
            examples=["+79161234567"],
        ),
    ]
    referral_code: Annotated[
        str,
        Field(
            description="One-time referral invitation code",
            min_length=12,
            max_length=128,
            examples=["invite-code"],
        ),
    ]
    agree_terms: Annotated[
        bool,
        Field(
            description="Accept terms of use and privacy policy",
            examples=[True],
        ),
    ]
    agree_marketing: Annotated[
        bool,
        Field(
            default=False,
            description="Accept for mailing",
            examples=[False],
        ),
    ]


class TokenResponse(BaseModel):
    """Standard JWT bearer token response."""

    model_config = ConfigDict(from_attributes=True)

    access_token: Annotated[
        str,
        Field(
            description="JWT access token",
            examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
        ),
    ]
    token_type: Annotated[
        str,
        Field(
            default="bearer",
            description="Token type (always 'bearer')",
            examples=["bearer"],
        ),
    ]


class UserResponse(BaseModel):
    """Authenticated user profile information."""

    model_config = ConfigDict(from_attributes=True)

    id: Annotated[
        uuid.UUID,
        Field(
            description="Unique numeric user identifier",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]
    email: Annotated[
        EmailStr,
        Field(
            description="User's registered email address",
            examples=["user@example.com"],
        ),
    ]
    full_name: Annotated[
        str | None,
        Field(
            description="User's full name if provided during registration",
            examples=["John Doe"],
        ),
    ]
    company_name: Annotated[
        str | None,
        Field(
            description="Company or organization name",
            examples=["ООО «Поставщик»"],
        ),
    ]
    phone: Annotated[
        str | None,
        Field(
            description="Phone number with country code, as provided at registration",
            examples=["+79161234567"],
        ),
    ]
    contact_email: Annotated[
        str | None,
        Field(
            description="Optional contact email different from login (used in email signatures)",
            examples=["sales@corp.ru"],
        ),
    ]
    business_info: Annotated[
        str | None,
        Field(
            description="Custom signature / business card text appended to request emails (overrides default)",
            examples=[
                "С Уважением,\nспециалист отдела закупок\nИван Иванов\n(Email для связи: ivan@corp.ru)"
            ],
        ),
    ]
    reminder_text: Annotated[
        str,
        Field(
            default=DEFAULT_REMINDER_TEXT,
            description=(
                "Text of the reminder to silent suppliers, one for all "
                "requests; {дата} becomes the day of the first letter"
            ),
        ),
    ]
    agree_terms: Annotated[
        bool,
        Field(
            description="Whether the required data processing consent is active"
        ),
    ]
    consent_revoked_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="UTC timestamp when required consent was revoked",
        ),
    ]
    deleted_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="UTC timestamp when the account was deleted",
        ),
    ]
    is_admin: Annotated[
        bool,
        Field(
            default=False,
            description="Whether the user has admin privileges",
        ),
    ]
    subscription: Annotated[
        SubscriptionResponse | None,
        Field(
            default=None,
            description="Current subscription, if assigned",
        ),
    ]


class ConsentActionRequest(BaseModel):
    """Payload confirming a sensitive consent/account action."""

    acknowledged: Annotated[
        bool,
        Field(
            description="User confirms they understand the service access impact",
            examples=[True],
        ),
    ]
    reason: Annotated[
        str | None,
        Field(
            default=None,
            max_length=500,
            description="Optional user-provided reason",
        ),
    ] = None


class ConsentActionResponse(BaseModel):
    """Result of a consent revocation or account deletion."""

    status: Annotated[str, Field(examples=["consent_revoked"])]
    message: Annotated[str, Field(examples=["Account access disabled"])]


class UserUpdate(BaseModel):
    """Payload for updating user profile fields."""

    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    full_name: Annotated[
        str | None,
        Field(
            default=None,
            description="Full legal name of the user",
            min_length=2,
            max_length=100,
            examples=["John Doe"],
        ),
    ]
    company_name: Annotated[
        str | None,
        Field(
            default=None,
            description="Company or organization name",
            min_length=2,
            max_length=150,
            examples=["ООО «Поставщик»"],
        ),
    ]
    contact_email: Annotated[
        str | None,
        Field(
            default=None,
            description="Contact email different from login",
            examples=["sales@corp.ru"],
        ),
    ]
    business_info: Annotated[
        str | None,
        Field(
            default=None,
            description="Custom signature / business card text",
            examples=[
                "С Уважением,\nспециалист отдела закупок\nИван Иванов\n(Email для связи: ivan@corp.ru)"
            ],
        ),
    ]
    reminder_text: Annotated[
        str | None,
        Field(
            default=None,
            min_length=1,
            max_length=REMINDER_TEXT_MAX_LENGTH,
            description="Own text of the reminder to silent suppliers",
        ),
    ]
