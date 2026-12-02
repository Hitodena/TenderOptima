from enum import StrEnum


class RequestStatus(StrEnum):
    """Lifecycle status of a user search/mailing request (DRAFT -> SEARCHING -> ACTIVE etc)."""

    DRAFT = "draft"  # after creating request
    SEARCHING = "searching"  # background parser task running (long timeout)
    ACTIVE = "active"  # after search
    QUEUED = "queued"  # mailing in progress
    COMPLETED = "completed"  # terminal state after send_emails finished
    CLOSED = "closed"  # user closed request


class RequestSupplierStatus(StrEnum):
    """Per-supplier sending + reply lifecycle for a request."""

    PENDING = "pending"  # found via search or manual add, waiting to be mailed
    SENT = "sent"  # SMTP send succeeded
    FAILED = "failed"  # SMTP error
    REPLIED = "replied"  # IMAP poll detected reply → EmailMessage row created


class SupplierSource(StrEnum):
    """Origin of a supplier record (for analytics + dedup rules)."""

    MANUAL = "manual"  # added by user via /suppliers POST
    PARSER = "parser"  # discovered via Google parser
    ADMIN = "admin"  # reserved for future bulk admin import
    IMPORT = "import"  # reserved for CSV/Excel bulk
    DEMO = "demo"  # fictional supplier of the onboarding sample request


class SupplierEmailPreferenceStatus(StrEnum):
    """Platform-wide RFQ mailing preference for a supplier email."""

    SUBSCRIBED = "subscribed"
    UNSUBSCRIBED = "unsubscribed"


class SupplierPreferenceTokenPurpose(StrEnum):
    """Signed-link purpose for public preference pages and one-click POST."""

    SUBSCRIBE = "subscribe"
    UNSUBSCRIBE = "unsubscribe"


class MailAccountSource(StrEnum):
    """How a centralized mailbox was created and may be assigned."""

    ADMIN = "admin"
    CUSTOM = "custom"


class EmailMessageDirection(StrEnum):
    """Direction of an EmailMessage (threaded conversation item)."""

    INCOMING = "incoming"
    OUTGOING = "outgoing"


class EmailTemplateCategory(StrEnum):
    """Template scope: quick inbox replies vs outbound supplier letters."""

    QUICK_REPLY = "quick_reply"
    LETTER = "letter"


class RequestHistoryGroup(StrEnum):
    """Tab groups for the request search history page."""

    ACTIVE = "active"
    CLOSED = "closed"
    # one list without the active/closed split (the history page uses it)
    ALL = "all"


class TZAnalysisHistoryGroup(StrEnum):
    """Tab groups for the TZ analysis history page."""

    ACTIVE = "active"
    COMPLETED = "completed"


class TZAnalysisRunStatus(StrEnum):
    """Lifecycle of a TZ vs KP analysis session."""

    DRAFT = "draft"
    ACTIVE = "active"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TZAnalysisStatus(StrEnum):
    MET = "met"
    PARTIAL = "partial"
    MISSING = "missing"
    NOT_FOUND = "not_found"
    NOT_COMPARE = "not_compare"  # manual only; excluded from supplier letters


class ValueOrigin(StrEnum):
    """How a commercial offer numeric value was obtained."""

    EXTRACTED = "extracted"
    CALCULATED = "calculated"


class TZAnalysisSupplierStatus(StrEnum):
    """Per-supplier KP extraction and comparison lifecycle."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SubscriptionPlan(StrEnum):
    """Tariff tier for a user subscription."""

    TEST = "test"
    MINI = "mini"
    STARTER = "starter"
    BASIC = "basic"
    ADVANCED = "advanced"
    EXTENDED = "extended"
    CORPORATE = "corporate"


class SubscriptionGeo(StrEnum):
    """Billing geography (reserved for multi-currency admin)."""

    BY = "BY"
    US = "US"


class SubscriptionPaymentMethod(StrEnum):
    """Online payment method selected by the user for bePaid checkout."""

    CARD = "card"
    SBP = "sbp"
    EPOS = "epos"
    ERIP = "erip"


class SubscriptionPaymentStatus(StrEnum):
    """Lifecycle of a subscription online payment attempt."""

    PENDING = "pending"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    EXPIRED = "expired"


class ConsultationRole(StrEnum):
    """Role of the person requesting a consultation from the landing form."""

    PROCUREMENT_MANAGER = "procurement_manager"
    TENDER_SPECIALIST = "tender_specialist"
    TECH_SPECIALIST = "tech_specialist"
    DIRECTOR = "director"
    OTHER = "other"


class ConsultationRequestType(StrEnum):
    """What the lead is asking for from the landing form."""

    DEMO = "demo"
    TRIAL = "trial"


class ConsultationStatus(StrEnum):
    """Lifecycle status of a consultation lead."""

    NEW = "new"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    REJECTED = "rejected"


class CooperationLeadStatus(StrEnum):
    """Lifecycle of a supplier cooperation invitation lead."""

    NEW = "new"
    APPROVED = "approved"
    CANCELLED = "cancelled"


class TZCreationMode(StrEnum):
    """How a TZ creation wizard session was started (Module 3)."""

    FROM_SCRATCH = "from_scratch"  # user describes an abstract idea
    REFINE_EXISTING = "refine_existing"  # user uploads an existing TZ


class TZCreationStatus(StrEnum):
    """Lifecycle of a TZ creation wizard session."""

    DRAFT = "draft"  # created, refine_existing waiting for TZ upload
    PROCESSING = "processing"  # extracting an uploaded TZ file
    ACTIVE = "active"  # ready for chat turns
    COMPLETED = "completed"  # finalized into a TZAnalysis row
    FAILED = "failed"


class TZCreationMessageRole(StrEnum):
    """Author of a single TZ creation wizard chat message."""

    USER = "user"
    ASSISTANT = "assistant"
