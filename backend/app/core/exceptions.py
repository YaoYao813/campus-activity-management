import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.constants import ERROR_HTTP_STATUS, ERROR_MESSAGES, ErrorCode

logger = logging.getLogger("campushub")


class AppError(Exception):
    def __init__(self, code: int, message: str | None = None, http_status: int | None = None):
        self.code = int(code)
        self.message = message or ERROR_MESSAGES.get(self.code, "请求失败")
        self.http_status = http_status or ERROR_HTTP_STATUS.get(self.code, 400)
        super().__init__(self.message)


def _error_response(code: int, message: str, http_status: int) -> JSONResponse:
    return JSONResponse(
        status_code=http_status,
        content={"code": int(code), "message": message, "data": None},
    )


def _validation_message(exc: RequestValidationError) -> str:
    errors = exc.errors()
    if not errors:
        return ERROR_MESSAGES[ErrorCode.BAD_REQUEST]
    first = errors[0]
    msg = str(first.get("msg", ""))
    if msg.startswith("Value error, "):
        msg = msg[len("Value error, ") :]
    loc = ".".join(str(x) for x in first.get("loc", []) if x not in ("body", "query", "path"))
    if loc:
        return f"参数校验失败：{loc} {msg}"
    return f"参数校验失败：{msg}"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.code, exc.message, exc.http_status)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(ErrorCode.BAD_REQUEST, _validation_message(exc), 400)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _error_response(ErrorCode.NOT_FOUND, ERROR_MESSAGES[ErrorCode.NOT_FOUND], 404)
        if exc.status_code == 405:
            return _error_response(
                ErrorCode.METHOD_NOT_ALLOWED, ERROR_MESSAGES[ErrorCode.METHOD_NOT_ALLOWED], 405
            )
        return _error_response(
            ErrorCode.BAD_REQUEST,
            str(exc.detail),
            exc.status_code if exc.status_code < 500 else 400,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception: %s", exc)
        return _error_response(ErrorCode.SERVER_ERROR, ERROR_MESSAGES[ErrorCode.SERVER_ERROR], 500)
