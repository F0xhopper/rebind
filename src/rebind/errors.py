"""Everything that can stop a book, each with a stable code the API and command line can show."""


class RebindError(Exception):
    code = "error"

    def __init__(self, message: str, **extra):
        super().__init__(message)
        self.message, self.extra = message, extra


class SourceNotSupported(RebindError):
    code = "source_not_supported"


class FileProtected(RebindError):
    code = "file_protected"


class FileUnreadable(RebindError):
    code = "file_unreadable"


class TooLarge(RebindError):
    code = "too_large"


class DetailsNotConfirmed(RebindError):
    code = "details_not_confirmed"


class EngineNotReady(RebindError):
    code = "engine_not_ready"


class PageUnread(RebindError):
    """A page no reader could read. Never skipped quietly."""

    code = "page_unread"


class BuildInvalid(RebindError):
    """The finished EPUB did not pass the validator."""

    code = "build_invalid"


class Paused(RebindError):
    """Stopped with everything kept; running again carries on."""

    code = "paused"
    reason = "paused"


class CapReached(Paused):
    reason = "cap_reached"


class ProviderCredit(Paused):
    """The provider's account has run dry. Never retried: waiting does not fill an account."""

    reason = "provider_credit"


class ProviderDown(Paused):
    reason = "provider_down"


class Cancelled(Paused):
    reason = "cancelled"
