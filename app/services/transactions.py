from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.transactions import Transaction
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.exceptions.transaction import TransactionNotFound

def create_transaction(db: Session, user_id: int, account_id: int, userdata: TransactionCreate):
    transaction = Transaction(
        user_id=user_id,
        account_id=account_id,
        type=userdata.type,
        category_id=userdata.category_id,
        amount=userdata.amount,
        description=userdata.description
    )
    try:
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
    except SQLAlchemyError:
        db.rollback()
        raise

    return transaction

def get_transactions(db: Session, user_id: int, account_id: int):
    transactions = db.scalars(select(Transaction).where(Transaction.user_id == user_id, Transaction.account_id == account_id)).all()

    return transactions

def get_transaction(db: Session, user_id: int, account_id: int, transaction_id: int):
    transaction = db.scalars(select(Transaction).where(
        Transaction.user_id == user_id,
        Transaction.account_id == account_id,
        Transaction.id == transaction_id
    )).one_or_none()

    if not transaction:
        raise TransactionNotFound

    return transaction

def update_transaction(db: Session, user_id: int, account_id: int, transaction_id: int, userdata: TransactionUpdate):
    transaction = get_transaction(db, user_id, account_id, transaction_id)
    
    update_data = userdata.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(transaction, key, value)

    try:
        db.commit()
        db.refresh(transaction)
    except SQLAlchemyError:
        db.rollback()
        raise

    return transaction

def delete_transaction(
        db: Session,
        user_id: int,
        account_id: int,
        transaction_id: int
        ):
    transaction = db.scalars(
        select(
            Transaction
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.account_id == account_id,
            Transaction.id == transaction_id
            )
        ).one_or_none()

    if not transaction:
        raise TransactionNotFound

    try:
        db.delete(transaction)
        db.commit()
    except SQLAlchemyError: 
        db.rollback()
        raise

