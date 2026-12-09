from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased

from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.enums.transaction import TransactionType
from app.exceptions.account import AccountNotFound
from app.models.categories import Category
from app.models.transactions import Transaction
from app.models.accounts import Account
from app.models.transfers import Transfer
from app.models.users import User
from app.services.accounts import get_account, get_account_balances, get_accounts

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)


def _page_user(
    request: Request,
    response: Response,
    db: Session,
) -> User | None:
    try:
        return get_current_user(
            response=response,
            access_token=request.cookies.get("access_token"),
            refresh_token=request.cookies.get("refresh_token"),
            db=db,
        )
    except HTTPException as error:
        if error.status_code == 401:
            return None
        raise


def _include_auth_cookies(response: Response, page_response: Response) -> Response:
    for cookie in response.headers.getlist("set-cookie"):
        page_response.headers.append("set-cookie", cookie)
    return page_response


def _transaction_categories(db: Session, user_id: int) -> list[dict[str, int | str]]:
    categories = db.scalars(
        select(Category)
        .where(
            or_(
                Category.user_id.is_(None),
                Category.user_id == user_id,
            )
        )
        .order_by(Category.name)
    ).all()
    return [
        {
            "id": category.id,
            "name": category.name,
            "type": category.type.value,
        }
        for category in categories
        if not (
            category.user_id is None
            and category.name in {"Commission", "Income transfer", "Outgoing transfer"}
        )
    ]


@router.get("/dashboard/accounts", include_in_schema=False)
def accounts_page(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    current_user = _page_user(request, response, db)
    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    accounts = get_accounts(db, current_user.id)
    balances_by_id = {
        balance["id"]: balance
        for balance in get_account_balances(db, current_user.id)
    }
    account_items = [
        {
            "account": account,
            "balance": balances_by_id[account.id]["balance"],
        }
        for account in accounts
    ]
    source_account = aliased(Account)
    destination_account = aliased(Account)
    transfers = db.execute(
        select(
            Transfer,
            source_account.name,
            source_account.currency,
            destination_account.name,
        )
        .join(
            source_account,
            source_account.id == Transfer.source_account_id,
        )
        .join(
            destination_account,
            destination_account.id == Transfer.destination_account_id,
        )
        .where(Transfer.user_id == current_user.id)
        .order_by(Transfer.transfer_date.desc(), Transfer.id.desc())
    ).all()
    transfer_items = [
        {
            "transfer": transfer,
            "source_name": source_name,
            "source_currency": source_currency,
            "destination_name": destination_name,
        }
        for transfer, source_name, source_currency, destination_name in transfers
    ]
    transaction_categories = _transaction_categories(db, current_user.id)

    page_response = templates.TemplateResponse(
        request=request,
        name="accounts.html",
        context={
            "accounts": account_items,
            "total_balance": sum(
                (item["balance"] for item in account_items),
                start=0,
            ),
            "transaction_categories": transaction_categories,
            "transfers": transfer_items,
        },
    )
    return _include_auth_cookies(response, page_response)


@router.get("/dashboard/accounts/{account_id}", include_in_schema=False)
def account_page(
    account_id: int,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    current_user = _page_user(request, response, db)
    if current_user is None:
        return RedirectResponse("/login", status_code=303)

    try:
        account = get_account(db, current_user.id, account_id)
    except AccountNotFound:
        raise HTTPException(status_code=404, detail="Account not found")

    balances_by_id = {
        balance["id"]: balance
        for balance in get_account_balances(db, current_user.id)
    }
    account_balance = balances_by_id[account.id]
    transactions = db.execute(
        select(
            Transaction.id,
            Transaction.category_id,
            Transaction.type,
            Transaction.transaction_date,
            Category.name,
            Transaction.description,
            Transaction.amount,
        )
        .join(Category, Transaction.category_id == Category.id)
        .where(
            Transaction.user_id == current_user.id,
            Transaction.account_id == account.id,
        )
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
    ).all()
    transaction_items = [
        {
            "id": transaction_id,
            "category_id": category_id,
            "type": transaction_type.value,
            "date": transaction_date,
            "category": category_name,
            "description": description,
            "amount": amount,
            "is_income": transaction_type == TransactionType.INCOME,
            "is_transfer": category_name in {
                "Commission",
                "Income transfer",
                "Outgoing transfer",
            },
        }
        for (
            transaction_id,
            category_id,
            transaction_type,
            transaction_date,
            category_name,
            description,
            amount,
        ) in transactions
    ]

    page_response = templates.TemplateResponse(
        request=request,
        name="account_detail.html",
        context={
            "account": account,
            "balance": account_balance["balance"],
            "income": account_balance["income"] - account_balance["incoming"],
            "expense": account_balance["expense"] - account_balance["outgoing"],
            "incoming": account_balance["incoming"],
            "outgoing": account_balance["outgoing"],
            "accounts": [{"account": account}],
            "transaction_categories": _transaction_categories(db, current_user.id),
            "transactions": transaction_items,
        },
    )
    return _include_auth_cookies(response, page_response)
