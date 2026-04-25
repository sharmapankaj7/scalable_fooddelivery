"""Standardized error format: {code, message, correlationId}."""
from contextvars import ContextVar
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code


def _payload(code: str, message: str) -> dict:
    return {"code": code, "message": message, "correlationId": correlation_id_ctx.get()}


async def app_error_handler(_: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content=_payload(exc.code, exc.message))


async def http_error_handler(_: Request, exc: StarletteHTTPException):
    code_map = {404: "NOT_FOUND", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 409: "CONFLICT"}
    code = code_map.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(status_code=exc.status_code, content=_payload(code, str(exc.detail)))


async def validation_error_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=_payload("VALIDATION_ERROR", str(exc.errors())))


async def unhandled_error_handler(_: Request, exc: Exception):
    return JSONResponse(status_code=500, content=_payload("INTERNAL_ERROR", "Unexpected error"))


def register_error_handlers(app):
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
