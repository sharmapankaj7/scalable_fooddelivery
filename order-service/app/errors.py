from contextvars import ContextVar
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")


class AppError(Exception):
    def __init__(self, code, message, status_code=400):
        self.code = code; self.message = message; self.status_code = status_code


def _p(c, m): return {"code": c, "message": m, "correlationId": correlation_id_ctx.get()}


async def app_error_handler(_, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content=_p(exc.code, exc.message))


async def http_error_handler(_, exc: StarletteHTTPException):
    code = {404: "NOT_FOUND", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 409: "CONFLICT"}.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(status_code=exc.status_code, content=_p(code, str(exc.detail)))


async def validation_error_handler(_, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=_p("VALIDATION_ERROR", str(exc.errors())))


async def unhandled_error_handler(_, exc: Exception):
    return JSONResponse(status_code=500, content=_p("INTERNAL_ERROR", "Unexpected error"))


def register_error_handlers(app):
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
