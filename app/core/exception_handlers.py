from decimal import Decimal
from math import isfinite

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .exceptions import (
    ConflictError,
    NotFoundError,
    InvalidUpstreamResponse,
    ServiceUnavailable,
    UpstreamTimeout,
)


async def upstream_error(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, UpstreamTimeout):
        return JSONResponse(
            status_code=504, content={"detail": "Support request timed out."}
        )
    if isinstance(exc, ServiceUnavailable):
        return JSONResponse(status_code=503, content={"detail": "Support unavailable."})
    return JSONResponse(
        status_code=502, content={"detail": "Invalid support response."}
    )


async def conflict(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


async def not_found(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # A rejected non-finite input cannot be echoed as a JSON number.
    errors = jsonable_encoder(
        exc.errors(),
        custom_encoder={
            Decimal: str,
            float: lambda value: value if isfinite(value) else str(value),
        },
    )
    return JSONResponse(status_code=422, content={"detail": errors})


def register_exception_handlers(app: FastAPI) -> None:
    for error in (InvalidUpstreamResponse, ServiceUnavailable, UpstreamTimeout):
        app.add_exception_handler(error, upstream_error)
    app.add_exception_handler(ConflictError, conflict)
    app.add_exception_handler(NotFoundError, not_found)
    app.add_exception_handler(RequestValidationError, validation_error)
