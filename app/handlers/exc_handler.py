from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions.account import AccountNotFound


def account_not_found_handler(
    request: Request,
    exc: AccountNotFound
):
    return JSONResponse(
        status_code=404,
        content={"detail": "Account not found"}
    )