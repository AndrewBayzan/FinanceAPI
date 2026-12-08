from fastapi import FastAPI

from app.routes.users import router as users_router
from app.routes.auth import router as auth_router
from app.routes.account import router as account_router
from app.routes.transaction import router as transaction_router
from app.routes.transfer import router as transfer_router

from app.exceptions.account import AccountNotFound
from app.handlers.exc_handler import account_not_found_handler

app = FastAPI()

app.include_router(users_router)
app.include_router(auth_router)
app.include_router(account_router)
app.include_router(transaction_router)
app.include_router(transfer_router)


app.add_exception_handler(
    AccountNotFound,
    account_not_found_handler
)

@app.get("/home")
def home():
    return "Hello World"