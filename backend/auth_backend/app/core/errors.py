"""Error helpers. Errors use the format the frontend expects:
{"detail": {"code": "...", "message": "..."}}
"""

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def api_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Turn FastAPI validation errors into the same {code, message} format."""
    parts = []
    for err in exc.errors():
        location = ".".join(str(x) for x in err.get("loc", ()) if x not in ("body", "query", "path"))
        message = str(err.get("msg", "Invalid value"))
        parts.append(f"{location}: {message}" if location else message)
    return JSONResponse(
        status_code=422,
        content={"detail": {"code": "invalid_input", "message": "; ".join(parts) or "Invalid input."}},
    )
