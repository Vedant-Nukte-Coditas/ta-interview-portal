from ninja.errors import HttpError


class ApiError(HttpError):
    """HttpError that also carries the machine code (and optional field errors) of the body."""

    def __init__(self, status_code, detail, code, errors=None):
        super().__init__(status_code, detail)
        self.code = code
        self.errors = errors
