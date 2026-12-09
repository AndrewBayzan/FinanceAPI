from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.routes.users import router as users_router
from app.routes.auth import router as auth_router
from app.routes.account import router as account_router
from app.routes.transaction import router as transaction_router
from app.routes.transfer import router as transfer_router
from app.routes.pages import router as pages_router

from app.exceptions.account import AccountNotFound
from app.handlers.exc_handler import account_not_found_handler

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI()
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)
templates = Jinja2Templates(directory=BASE_DIR / "templates")

app.include_router(users_router)
app.include_router(auth_router)
app.include_router(account_router)
app.include_router(transaction_router)
app.include_router(transfer_router)
app.include_router(pages_router)


app.add_exception_handler(
    AccountNotFound,
    account_not_found_handler
)


@app.get("/", include_in_schema=False)
@app.get("/home", include_in_schema=False)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={},
    )


@app.get("/login", include_in_schema=False)
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={},
    )


@app.get("/register", include_in_schema=False)
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={},
    )