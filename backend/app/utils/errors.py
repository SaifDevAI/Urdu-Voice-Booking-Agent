"""Custom exceptions and FastAPI global exception handlers."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.utils.logger import get_logger

logger = get_logger("app.errors")


class AppException(Exception):
    """Base application exception mapped to a clean HTTP response."""

    def __init__(self, detail: str, status_code: int = 400, error_code: str = "app_error"):
        self.detail = detail
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(detail)


class NotFoundError(AppException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(detail, status.HTTP_404_NOT_FOUND, "not_found")


class ConflictError(AppException):
    def __init__(self, detail: str = "Resource conflict"):
        super().__init__(detail, status.HTTP_409_CONFLICT, "conflict")


class UnauthorizedError(AppException):
    def __init__(self, detail: str = "Could not validate credentials"):
        super().__init__(detail, status.HTTP_401_UNAUTHORIZED, "unauthorized")


class ForbiddenError(AppException):
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(detail, status.HTTP_403_FORBIDDEN, "forbidden")


class BadRequestError(AppException):
    def __init__(self, detail: str = "Invalid request"):
        super().__init__(detail, status.HTTP_400_BAD_REQUEST, "bad_request")


class ServiceUnavailableError(AppException):
    def __init__(self, detail: str = "External service not configured"):
        super().__init__(detail, status.HTTP_503_SERVICE_UNAVAILABLE, "service_unavailable")


class DatabaseUnavailableError(AppException):
    def __init__(self, detail: str = "MongoDB is unavailable"):
        super().__init__(detail, status.HTTP_503_SERVICE_UNAVAILABLE, "database_unavailable")


def register_exception_handlers(app: FastAPI) -> None:
    """Register uniform exception handlers on the FastAPI application."""

    @app.exception_handler(AppException)
    async def app_exception_handler(_request: Request, exc: AppException) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "error_code": exc.error_code},
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": "Validation error",
                "error_code": "validation_error",
                "errors": exc.errors(),
            },
        )

    @app.exception_handler(PyMongoError)
    async def mongo_exception_handler(_request: Request, exc: PyMongoError) -> JSONResponse:
        logger.error("MongoDB operation failed: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Database service unavailable. Ensure MongoDB is running.",
                "error_code": "database_unavailable",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Internal server error",
                "error_code": "internal_server_error",
            },
        )
