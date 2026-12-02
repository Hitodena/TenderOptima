import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.enums import RequestHistoryGroup, RequestStatus

REPLY_PREVIEW_LENGTH = 140


def reply_preview(body: str | None) -> str | None:
    """First words of a supplier letter on one line, greeting included."""
    if not body:
        return None
    text = " ".join(body.split())
    if not text:
        return None
    if len(text) > REPLY_PREVIEW_LENGTH:
        text = text[:REPLY_PREVIEW_LENGTH].rsplit(" ", 1)[0] + "…"
    return text


class RequestCreate(BaseModel):
    """Minimal payload for creating a new supplier search request."""

    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    query: Annotated[
        str,
        Field(
            description="Main search query describing the product needed",
            min_length=3,
            max_length=500,
            examples=["промышленные насосы"],
        ),
    ]
    delivery_region: Annotated[
        str,
        Field(
            ...,
            description="Preferred delivery region or country",
            max_length=100,
            examples=["Минск"],
        ),
    ]


class RequestFromBookmarksCreate(BaseModel):
    """Create a request from a supplier bookmark list, skipping search."""

    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    query: Annotated[
        str,
        Field(
            description="Request title shown to the user and in email subject",
            min_length=3,
            max_length=500,
            examples=["Насосы для котельной"],
        ),
    ]
    delivery_region: Annotated[
        str,
        Field(
            description="Preferred delivery region or country",
            max_length=100,
            examples=["Минск"],
        ),
    ]
    bookmark_list_id: Annotated[
        uuid.UUID,
        Field(description="Supplier bookmark list to import"),
    ]


class RequestResponse(BaseModel):
    """Full representation of a user request."""

    model_config = ConfigDict(from_attributes=True)

    id: Annotated[
        uuid.UUID,
        Field(
            description="Unique request identifier",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]
    user_id: Annotated[
        uuid.UUID,
        Field(
            description="Owner of the request",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]
    query: Annotated[
        str,
        Field(
            description="Original search query", examples=["industrial pumps"]
        ),
    ]
    is_multi_position: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "True when the request was created with multiple "
                "procurement positions"
            ),
        ),
    ] = False
    status: Annotated[
        RequestStatus,
        Field(
            description="Current lifecycle status of the request",
            examples=[RequestStatus.ACTIVE],
        ),
    ]
    is_demo: Annotated[
        bool,
        Field(
            default=False,
            description="Sample request of the onboarding tour",
        ),
    ] = False
    remind_enabled: Annotated[
        bool,
        Field(
            default=False,
            description="Remind silent suppliers once after the mailing",
        ),
    ] = False
    reminder_sent_at: Annotated[
        datetime | None,
        Field(
            default=None,
            description="When the reminders to silent suppliers went out",
        ),
    ] = None
    delivery_region: Annotated[
        str | None,
        Field(description="Requested delivery region", examples=["Minsk"]),
    ]
    description: Annotated[
        str | None,
        Field(
            description="Detailed requirements",
            examples=["High pressure centrifugal pumps"],
        ),
    ]
    additional_params: Annotated[
        list | None,
        Field(
            default=None,
            description="Selected optional parameters for the outgoing email",
        ),
    ]
    attachment_paths: Annotated[
        list | None,
        Field(
            default=None,
            description="Paths for attachments of the request",
        ),
    ]
    email_message: Annotated[
        str | None,
        Field(
            default=None,
            description="Generated email message of the request",
        ),
    ]
    email_subject: Annotated[
        str | None,
        Field(
            default=None,
            description="User-editable email subject",
            max_length=255,
        ),
    ]
    created_at: Annotated[
        datetime,
        Field(
            description="Creation timestamp", examples=["2025-01-15T10:30:00Z"]
        ),
    ]
    supplier_messages_total: Annotated[
        int,
        Field(
            default=0,
            description="Total supplier email messages for the request",
        ),
    ] = 0
    supplier_messages_incoming: Annotated[
        int,
        Field(
            default=0,
            description="Incoming supplier email messages for the request",
        ),
    ] = 0
    supplier_messages_unread: Annotated[
        int,
        Field(
            default=0,
            description=(
                "Threads with unread incoming supplier replies "
                "(not opened since the last incoming message)"
            ),
        ),
    ] = 0
    supplier_messages_incoming_suppliers: Annotated[
        int,
        Field(
            default=0,
            description="Suppliers that sent at least one incoming email",
        ),
    ] = 0
    supplier_messages_sent: Annotated[
        int,
        Field(
            default=0,
            description="Request letters sent to suppliers (one per supplier)",
        ),
    ] = 0
    is_first_request: Annotated[
        bool,
        Field(
            default=False,
            description=(
                "True when this is the user's only request "
                "(used for first-search onboarding hints)"
            ),
        ),
    ] = False
    last_reply_from: Annotated[
        str | None,
        Field(
            default=None,
            description="Address of the newest supplier letter",
        ),
    ] = None
    last_reply_at: Annotated[
        datetime | None,
        Field(
            default=None, description="When the newest supplier letter came"
        ),
    ] = None
    last_reply_preview: Annotated[
        str | None,
        Field(
            default=None,
            description="First words of the newest supplier letter",
        ),
    ] = None

    # set by hand (draft / collecting / analysis); None = automatic
    stage_override: str | None = None
    # the last supplier search failed: why, for the buyer
    search_error: str | None = None
    stage: Annotated[
        str | None,
        Field(
            description=(
                "Where the request is for the buyer: searching, draft, "
                "collecting, analysis, chosen, closed"
            ),
            examples=["collecting"],
        ),
    ] = None

    @classmethod
    def from_model(
        cls,
        request: object,
        *,
        supplier_messages_total: int = 0,
        supplier_messages_incoming: int = 0,
        supplier_messages_unread: int = 0,
        supplier_messages_incoming_suppliers: int = 0,
        supplier_messages_sent: int = 0,
        is_first_request: bool = False,
        last_reply: object | None = None,
        stage: str | None = None,
    ) -> "RequestResponse":
        """Build response from ORM row plus optional message aggregates."""
        base = cls.model_validate(request)
        return base.model_copy(
            update={
                "last_reply_from": getattr(last_reply, "from_email", None),
                "last_reply_at": getattr(last_reply, "received_at", None),
                "last_reply_preview": reply_preview(
                    getattr(last_reply, "raw_body", None)
                ),
                "supplier_messages_total": supplier_messages_total,
                "supplier_messages_incoming": supplier_messages_incoming,
                "supplier_messages_unread": supplier_messages_unread,
                "supplier_messages_incoming_suppliers": (
                    supplier_messages_incoming_suppliers
                ),
                "supplier_messages_sent": supplier_messages_sent,
                "is_first_request": is_first_request,
                "stage": stage,
            }
        )


class Attachment(BaseModel):
    """Email attachment metadata."""

    model_config = ConfigDict(from_attributes=True)

    filename: Annotated[
        str,
        Field(
            description="Original filename of the attachment",
            examples=["quote.pdf"],
        ),
    ]
    content_type: Annotated[
        str | None,
        Field(
            description="MIME type of the file", examples=["application/pdf"]
        ),
    ]
    size: Annotated[
        int | None,
        Field(description="File size in bytes", examples=[245678]),
    ]
    path: Annotated[
        str | None,
        Field(
            description="Server path where the file is stored",
            examples=["/app/uploads/abc-uuid/quote.pdf"],
        ),
    ]


class LaunchMailingResponse(BaseModel):
    """Response when a mailing campaign is successfully queued."""

    model_config = ConfigDict(from_attributes=True)

    status: Annotated[
        RequestStatus,
        Field(description="Task status", examples=[RequestStatus.QUEUED]),
    ]
    request_id: Annotated[
        str,
        Field(
            description="ID of the request",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]
    pending: Annotated[
        int,
        Field(description="Number of pending suppliers", examples=[5]),
    ]


class TaskQueuedResponse(BaseModel):
    """Base response for any background task successfully queued."""

    model_config = ConfigDict(from_attributes=True)

    status: Annotated[
        str,
        Field(
            description="Task queue status",
            examples=["search_queued", "queued"],
        ),
    ]
    request_id: Annotated[
        str,
        Field(
            description="ID of the request",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]


class SearchQueuedResponse(TaskQueuedResponse):
    """Response when supplier search has been queued."""


class RequestUpdate(BaseModel):
    """Payload for updating optional fields before launching the request."""

    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    description: Annotated[
        str,
        Field(
            description="Detailed description of requirements",
            min_length=3,
            max_length=8000,
            examples=[
                "Высоконапорные центробежные насосы для химической промышленности"
            ],
        ),
    ]
    additional_params: Annotated[
        list | None,
        Field(
            default=None,
            description="Selected optional parameters for the outgoing email",
        ),
    ]
    is_multi_position: Annotated[
        bool | None,
        Field(
            default=None,
            description=(
                "True when the outgoing email describes multiple "
                "procurement positions"
            ),
        ),
    ] = None
    email_subject: Annotated[
        str | None, Field(default=None, max_length=255)
    ] = None
    attachments: Annotated[
        list[Attachment] | None,
        Field(
            default=None,
            description="List of attachments to include in the email",
        ),
    ]


class ReminderStateResponse(BaseModel):
    """The one reminder to silent suppliers of a request."""

    silent: Annotated[
        int,
        Field(description="Suppliers that got the letter and stay silent"),
    ]
    remind_enabled: bool
    reminder_sent_at: datetime | None = None
    # when the automatic reminder goes, if it is switched on
    due_at: datetime | None = None
    # the first letter of the request: the {дата} of the reminder text
    first_sent_at: datetime | None = None


class RequestEmailUpdate(BaseModel):
    """Payload for PATCH /email_message."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email_subject: Annotated[str | None, Field(default=None)] = None
    email_message: Annotated[str | None, Field(default=None)] = None
    # with email_message: update its parameter list and description from
    # the request instead of saving the text as it is
    refresh_params: bool = False
    # the "remind if they do not answer" switch on the letter check step
    remind_enabled: bool | None = None


class RequestCloseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Annotated[
        uuid.UUID,
        Field(
            description="Identifier of the closed request",
            examples=["123e4567-e89b-12d3-a456-426614174000"],
        ),
    ]


class RequestHistoryPageResponse(BaseModel):
    """Paginated request list for history tabs."""

    items: list[RequestResponse]
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)
    has_more: bool
    group: RequestHistoryGroup
    # group=all: every request after the filter, for «1 2 3 …» pages
    total: int | None = None


class ImportedPositionResponse(BaseModel):
    """One row of the buyer's Excel, to check before it goes into the letter."""

    row: int
    name: str
    quantity: float | None = None
    unit: str | None = None
    details: str | None = None


class PositionsImportResponse(BaseModel):
    sheet: str
    positions: list[ImportedPositionResponse]
    warnings: list[str] = []


class RequestStageUpdate(BaseModel):
    """Stage by hand: draft, collecting, analysis or closed; null = automatic."""

    stage: Literal["draft", "collecting", "analysis", "closed"] | None = None
