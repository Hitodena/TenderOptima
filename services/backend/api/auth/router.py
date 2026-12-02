import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.auth.helpers import user_to_response
from backend.api.auth.schemas import (
    ConsentActionRequest,
    ConsentActionResponse,
    RegisterCreate,
    TokenResponse,
    UserResponse,
    UserUpdate,
)
from backend.api.deps import get_current_user, get_session
from backend.celery_app.tasks.security_tasks import send_login_lockout_alert
from backend.core.config import get_config
from backend.db.dao import (
    MailAccountDAO,
    ReferralInvitationDAO,
    SubscriptionDAO,
    UserDAO,
)
from backend.db.models import User
from backend.enums import SubscriptionPlan
from backend.utils.jwt_utils import create_access_token
from backend.utils.legal_document_versions import stamp_consent_audit
from backend.utils.login_lockout import (
    raise_if_locked,
    record_failed_login,
    reset_login_lockout,
)
from backend.utils.reminder import DEFAULT_REMINDER_TEXT
from backend.utils.request_client_meta import client_ip, client_user_agent
from backend.utils.security import hash_password, verify_password
from backend.utils.user_utils import build_business_info

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        201: {"description": "User successfully created and JWT returned"},
        403: {"description": "Referral invitation is missing or already used"},
        409: {"description": "Email or phone already exists in the system"},
        422: {"description": "Validation error in request payload"},
    },
)
async def register(
    body: RegisterCreate,
    http_request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponse:
    """Creates a new user record. Returns a JWT access token on success. Fails
    with 409 if the email is already registered.
    """
    existing_user = await UserDAO.get_by_email(session, body.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )
    existing_phone = await UserDAO.get_by_phone(session, body.phone)
    if existing_phone:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this phone already exists",
        )
    if not body.agree_terms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Required personal data processing consent is missing",
        )

    invitation = await ReferralInvitationDAO.get_available_by_code_for_update(
        session, body.referral_code
    )
    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Регистрация доступна только по действительной ссылке-приглашению",
        )

    consent = stamp_consent_audit(
        ip_address=client_ip(http_request),
        user_agent=client_user_agent(http_request),
        agree_marketing=body.agree_marketing,
    )
    hashed_password = hash_password(body.password)
    user = User(
        email=body.email,
        hashed_password=hashed_password,
        full_name=body.full_name,
        company_name=body.company_name,
        phone=body.phone,
        agree_terms=body.agree_terms,
        agree_marketing=body.agree_marketing,
        terms_accepted_at=consent.terms_accepted_at,
        terms_version=consent.terms_version,
        privacy_version=consent.privacy_version,
        consent_ip=consent.consent_ip,
        consent_user_agent=consent.consent_user_agent,
        marketing_consent_at=consent.marketing_consent_at,
        marketing_consent_version=consent.marketing_consent_version,
        ref_by=invitation.inviter_name,
        referral_invitation_id=invitation.id,
        last_login_at=datetime.now(UTC),
    )
    user.business_info = build_business_info(user)
    try:
        session.add(user)
        await session.flush()
        await ReferralInvitationDAO.mark_used(
            session, invitation, user_id=user.id
        )
        await session.commit()
        await session.refresh(user)
    except Exception:
        await session.rollback()
        raise

    await SubscriptionDAO.upsert_for_user(
        session,
        user.id,
        plan=SubscriptionPlan.TEST.value,
        module_1_enabled=True,
        module_2_enabled=True,
    )
    await _assign_shared_mailbox(session, user.id)

    access_token = create_access_token(data={"sub": user.email})
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Authenticate user and obtain JWT",
    responses={
        200: {"description": "Authentication successful, JWT returned"},
        401: {"description": "Invalid credentials provided"},
        422: {"description": "Invalid form data"},
    },
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TokenResponse:
    """
    OAuth2 password flow login. Returns JWT on successful credential
    validation.
    """
    user = await UserDAO.get_by_email(session, form_data.username)
    if user:
        raise_if_locked(user)
        if user.deleted_at is not None or user.consent_revoked_at is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account access is disabled",
            )

    if not user or not verify_password(
        form_data.password, user.hashed_password
    ):
        if user:
            send_alert = await record_failed_login(session, user)
            if send_alert and user.locked_until is not None:
                send_login_lockout_alert.delay(
                    user.email,
                    user.lockout_level,
                    user.locked_until.isoformat(),
                )
            if user.locked_until is not None:
                raise_if_locked(user)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    reset_login_lockout(user)
    user.last_login_at = datetime.now(UTC)
    session.add(user)
    await session.commit()

    access_token = create_access_token(data={"sub": user.email})
    return TokenResponse(access_token=access_token, token_type="bearer")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Retrieve current authenticated user",
    responses={
        200: {"description": "Current user profile returned"},
        401: {"description": "Missing or invalid JWT"},
    },
)
async def get_user(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    """
    Returns profile data for the currently authenticated user using the
    provided JWT.
    """
    return await user_to_response(session, current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current authenticated user profile",
    responses={
        200: {"description": "User profile updated successfully"},
        204: {"description": "No fields to update"},
        401: {"description": "Missing or invalid JWT"},
        422: {"description": "Validation error in request payload"},
    },
)
async def update_user(
    request: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    """
    Updates profile fields for the currently authenticated user.
    """
    has_updates = any(
        getattr(request, field) is not None
        for field in [
            "full_name",
            "company_name",
            "contact_email",
            "business_info",
            "reminder_text",
        ]
    )
    if not has_updates:
        return await user_to_response(session, current_user)

    # the default text is not stored: a later change of the default then
    # reaches everyone who never edited it
    reminder_is_default = (
        request.reminder_text is not None
        and request.reminder_text.strip() == DEFAULT_REMINDER_TEXT
    )
    updated_user = await UserDAO.update_contact_info(
        session,
        current_user.id,
        full_name=request.full_name,
        company_name=request.company_name,
        contact_email=request.contact_email,
        business_info=request.business_info,
        reminder_text=None if reminder_is_default else request.reminder_text,
        reset_reminder_text=reminder_is_default,
    )
    return await user_to_response(session, updated_user)


async def deactivate_user_subscription(
    session: AsyncSession,
    user: User,
) -> None:
    """Disable paid/product access after consent withdrawal or deletion."""
    subscription = await SubscriptionDAO.get_by_user_id(session, user.id)
    if subscription is None:
        return
    await SubscriptionDAO.update_fields(
        session,
        subscription.id,
        is_active=False,
        module_1_enabled=False,
        module_2_enabled=False,
    )


@router.post(
    "/me/consent/revoke",
    response_model=ConsentActionResponse,
    summary="Revoke required personal data processing consent",
)
async def revoke_my_consent(
    body: ConsentActionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ConsentActionResponse:
    """Record required consent withdrawal and disable service access."""
    if not body.acknowledged:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Consent withdrawal risks must be acknowledged",
        )
    updated_user = await UserDAO.revoke_required_consent(
        session,
        current_user.id,
        reason=body.reason,
    )
    await deactivate_user_subscription(session, updated_user)
    return ConsentActionResponse(
        status="consent_revoked",
        message="Required consent revoked; account access disabled",
    )


@router.delete(
    "/me",
    response_model=ConsentActionResponse,
    summary="Delete current user account",
)
async def delete_my_account(
    body: ConsentActionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> ConsentActionResponse:
    """Soft-delete and anonymize the current user account."""
    if not body.acknowledged:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Account deletion risks must be acknowledged",
        )
    deleted_user = await UserDAO.anonymize_account(
        session,
        current_user.id,
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        reason=body.reason,
    )
    await deactivate_user_subscription(session, deleted_user)
    return ConsentActionResponse(
        status="account_deleted",
        message="Account deleted and access disabled",
    )


async def _assign_shared_mailbox(session: AsyncSession, user_id) -> None:
    """A new user sends from the shared TenderOptima mailbox until they
    connect their own (owner 2026-12-02). A missing setting or mailbox is
    logged, never blocks the registration."""
    config = get_config()
    account_id = (
        config.default_user_mail_account_id or config.system_mail_account_id
    )
    if account_id is None:
        logger.warning("No shared mailbox configured for new users")
        return
    try:
        await MailAccountDAO.assign_admin_account(
            session, user_id=user_id, account_id=account_id
        )
    except (LookupError, PermissionError) as exc:
        logger.warning(
            "Shared mailbox not assigned",
            user_id=str(user_id),
            reason=str(exc),
        )
