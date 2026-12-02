from fastapi import HTTPException


class ApiError(HTTPException):
    """HTTP error with a stable machine-readable code. Rendered as {"error": {"code", "message"}}."""

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(status_code=status_code, detail=message)
        self.code = code
        self.message = message
