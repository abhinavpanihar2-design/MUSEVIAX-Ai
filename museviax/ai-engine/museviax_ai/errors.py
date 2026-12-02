"""Exceptions raised by the Museviax AI engine.

Every error carries a machine-readable `code` and a human-readable `message`
so the API can tell the customer exactly what went wrong.
"""


class MuseviaxAIError(Exception):
    code = "ai_error"

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code


class ImageValidationError(MuseviaxAIError):
    """The uploaded file is not a usable image."""

    code = "invalid_image"


class AnalysisError(MuseviaxAIError):
    """The image is valid, but an honest analysis could not be produced."""

    code = "analysis_failed"
