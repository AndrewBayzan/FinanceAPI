from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.enums.transaction import TransactionType
from app.models.accounts import Account
from app.models.categories import Category
from app.models.transactions import Transaction
from app.models.transfers import Transfer
from app.models.users import User
from app.services.accounts import delete_account
from app.services.transfer import delete_transfer


def test_deleting_account_removes_its_transactions_and_whole_transfers():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    try:
        with Session(engine) as db:
            user = User(
                username="cascade-user",
                email="cascade@example.com",
                password_hash="not-used",
            )
            db.add(user)
            db.flush()
            source = Account(
                user_id=user.id,
                name="Source",
                currency="RUB",
                initial_balance=Decimal("1000.00"),
            )
            destination = Account(
                user_id=user.id,
                name="Destination",
                currency="RUB",
                initial_balance=Decimal("0.00"),
            )
            db.add_all([source, destination])
            db.flush()

            income_transfer = Category(
                name="Income transfer",
                user_id=None,
                type=TransactionType.INCOME,
            )
            outgoing_transfer = Category(
                name="Outgoing transfer",
                user_id=None,
                type=TransactionType.EXPENSE,
            )
            groceries = Category(
                name="Groceries",
                user_id=user.id,
                type=TransactionType.EXPENSE,
            )
            db.add_all([income_transfer, outgoing_transfer, groceries])
            db.flush()

            transfer = Transfer(
                user_id=user.id,
                source_account_id=source.id,
                destination_account_id=destination.id,
                transfer_amount=Decimal("100.00"),
                commission=Decimal("0.00"),
            )
            db.add(transfer)
            db.flush()
            db.add_all(
                [
                    Transaction(
                        user_id=user.id,
                        account_id=source.id,
                        category_id=outgoing_transfer.id,
                        type=TransactionType.EXPENSE,
                        amount=Decimal("100.00"),
                        transfer_id=transfer.id,
                    ),
                    Transaction(
                        user_id=user.id,
                        account_id=destination.id,
                        category_id=income_transfer.id,
                        type=TransactionType.INCOME,
                        amount=Decimal("100.00"),
                        transfer_id=transfer.id,
                    ),
                    Transaction(
                        user_id=user.id,
                        account_id=source.id,
                        category_id=groceries.id,
                        type=TransactionType.EXPENSE,
                        amount=Decimal("25.00"),
                    ),
                ]
            )
            db.commit()
            source_id = source.id
            destination_id = destination.id
            user_id = user.id
            db.expunge_all()

            delete_account(db, user_id, source_id)

            assert db.get(Account, source_id) is None
            assert db.get(Account, destination_id) is not None
            assert db.scalars(select(Transfer)).all() == []
            assert db.scalars(select(Transaction)).all() == []
    finally:
        engine.dispose()


def test_deleting_transfer_removes_its_transactions_only():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    try:
        with Session(engine) as db:
            user = User(
                username="transfer-delete-user",
                email="transfer-delete@example.com",
                password_hash="not-used",
            )
            db.add(user)
            db.flush()
            source = Account(
                user_id=user.id,
                name="Source",
                currency="RUB",
                initial_balance=Decimal("1000.00"),
            )
            destination = Account(
                user_id=user.id,
                name="Destination",
                currency="RUB",
                initial_balance=Decimal("0.00"),
            )
            db.add_all([source, destination])
            db.flush()
            income_category = Category(
                name="Income transfer",
                user_id=None,
                type=TransactionType.INCOME,
            )
            db.add(income_category)
            db.flush()
            transfer = Transfer(
                user_id=user.id,
                source_account_id=source.id,
                destination_account_id=destination.id,
                transfer_amount=Decimal("100.00"),
                commission=Decimal("0.00"),
            )
            db.add(transfer)
            db.flush()
            transaction = Transaction(
                user_id=user.id,
                account_id=destination.id,
                category_id=income_category.id,
                type=TransactionType.INCOME,
                amount=Decimal("100.00"),
                transfer_id=transfer.id,
            )
            db.add(transaction)
            db.commit()

            user_id = user.id
            transfer_id = transfer.id
            transaction_id = transaction.id
            source_id = source.id
            destination_id = destination.id

            delete_transfer(db, user_id, transfer_id)

            assert db.get(Transfer, transfer_id) is None
            assert db.get(Transaction, transaction_id) is None
            assert db.get(Account, source_id) is not None
            assert db.get(Account, destination_id) is not None
    finally:
        engine.dispose()
