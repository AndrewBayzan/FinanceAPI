from sqlalchemy import delete, func, or_, select, case
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.models.accounts import Account
from app.models.transactions import Transaction
from app.models.transfers import Transfer
from app.models.categories import Category
from app.exceptions.account import AccountNotFound
from app.schemas.account import AccountCreate, AccountUpdate
from app.enums.transaction import TransactionType

def get_account_balances(
        db: Session,
        user_id: int
        ):


    income = func.coalesce(
        func.sum(
            case(
                (Transaction.type == TransactionType.INCOME, Transaction.amount),
                else_=0
            )
        ), 0
    ).label("income")

    expense = func.coalesce(
        func.sum(
            case(
                (Transaction.type == TransactionType.EXPENSE, Transaction.amount),
                else_=0
            )
        ), 0
    ).label("expense")

    incoming = func.coalesce(
        func.sum(
            case(
                (
                    (Category.name == "Income transfer") &
                    (Category.user_id.is_(None)) &
                    (Transaction.type == TransactionType.INCOME),
                    
                    Transaction.amount
            ),
                else_=0
            )
        ), 0
    ).label("incoming")

    outgoing = func.coalesce(
        func.sum(
            case(
                (
                    (Category.name == "Outgoing transfer") &
                    (Category.user_id.is_(None)) &
                    (Transaction.type == TransactionType.EXPENSE),
                    
                    Transaction.amount
            ),
                else_=0
            )
        ), 0
    ).label("outgoing")

    balance = (select(
        Account.id,
        Account.name,
        Account.initial_balance,
        income,
        expense,
        incoming,
        outgoing,
        (Account.initial_balance + income - expense).label("balance")
        )
        .where(
            Account.user_id == user_id
        )
        .outerjoin(
            Transaction, Account.id == Transaction.account_id
        )
        .outerjoin(Category, Transaction.category_id == Category.id)
        .group_by(
            Account.id,
            Account.name,
            Account.initial_balance
        )
        )

    balances = db.execute(balance).mappings().all()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "initial_balance": row["initial_balance"],
            "income" : row["income"],
            "expense": row["expense"],
            "incoming": row["incoming"],
            "outgoing": row["outgoing"],
            "balance": row["balance"]
        }
        for row in balances
    ]

def get_accounts(db: Session, user_id: int):
    accounts = db.scalars(select(Account).where(Account.user_id == user_id)).all()

    return accounts

def get_account(db: Session, user_id: int, account_id: int):
    account = db.scalars(select(Account).where(Account.user_id == user_id, Account.id == account_id)).one_or_none()
    if not account:
        raise AccountNotFound

    return account

def create_account(
                    db: Session,
                    userdata: AccountCreate,
                    user_id: int
                   ):
    account = Account(user_id=user_id ,name=userdata.name, initial_balance=userdata.initial_balance)
    try:
        db.add(account)
        db.commit()
        db.refresh(account)
    except SQLAlchemyError:
        db.rollback()
        
        raise

    return account

def update_account(db: Session, user_id: int, account_id: int, userdata: AccountUpdate):
    account = get_account(db, user_id, account_id)

    update_data = userdata.model_dump(exclude_unset=True, exclude_none=True)

    for key, value in update_data.items():
        setattr(account, key, value)

    try:
        db.commit()
        db.refresh(account)
    except SQLAlchemyError:
        db.rollback()
        raise

    return account

def delete_account(db: Session, user_id: int, account_id: int):
    account = db.scalars(select(Account).where(Account.user_id == user_id, Account.id == account_id)).one_or_none()
    if not account:
        raise AccountNotFound

    try:
        transfer_ids = db.scalars(
            select(Transfer.id).where(
                Transfer.user_id == user_id,
                or_(
                    Transfer.source_account_id == account_id,
                    Transfer.destination_account_id == account_id,
                ),
            )
        ).all()

        if transfer_ids:
            db.execute(
                delete(Transaction).where(
                    Transaction.user_id == user_id,
                    Transaction.transfer_id.in_(transfer_ids),
                )
            )
            db.execute(
                delete(Transfer).where(
                    Transfer.user_id == user_id,
                    Transfer.id.in_(transfer_ids),
                )
            )

        db.execute(
            delete(Transaction).where(
                Transaction.user_id == user_id,
                Transaction.account_id == account_id,
            )
        )
        db.delete(account)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
