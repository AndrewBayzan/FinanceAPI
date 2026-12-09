from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies.auth import get_current_user
from app.dependencies.database import get_db
from app.enums.transaction import TransactionType
from app.exceptions.account import AccountNotFound
from app.models.categories import Category
from app.models.transactions import Transaction
from app.models.users import User
from app.services.accounts import get_account, get_account_balances, get_accounts

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(
    directory=Path(__file__).resolve().parent.parent / "templates"
)


def _page_user(request: Request, db: Session) -> User | None:
    try:
        return get_current_user(request.cookies.get("access_token"), db)
    except HTTPException as error:
        if error.status_code == 401:
            return None
        raise


@router.get("/dashboard/accounts", include_in_schema=False)
def accounts_page(request: Request, db: Annotated[Session, Depends(get_db)]):
    current_user = _page_user(request, db)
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

    return templates.TemplateResponse(
        request=request,
        name="accounts.html",
        context={
            "accounts": account_items,
            "total_balance": sum(
                (item["balance"] for item in account_items),
                start=0,
            ),
        },
    )


@router.get("/dashboard/accounts/{account_id}", include_in_schema=False)
def account_page(
    account_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
    current_user = _page_user(request, db)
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
    transactions = db.execute(
        select(
            Transaction.transaction_date,
            Category.name,
            Transaction.description,
            Transaction.amount,
            Transaction.type,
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
            "date": transaction_date,
            "category": category_name,
            "description": description,
            "amount": amount,
            "is_income": transaction_type == TransactionType.INCOME,
        }
        for transaction_date, category_name, description, amount, transaction_type in transactions
    ]

    return templates.TemplateResponse(
        request=request,
        name="account_detail.html",
        context={
            "account": account,
            "balance": balances_by_id[account.id]["balance"],
            "transactions": transaction_items,
        },
    )
