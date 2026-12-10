from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.services.transactions as transaction_service
from app.exceptions.transaction import (
    TransferTransactionCannotBeDeleted,
    TransferTransactionCannotBeUpdated,
    TransferTransactionCategoryImmutable,
)
from app.schemas.transaction import TransactionUpdate


def test_transfer_transaction_category_cannot_be_changed(monkeypatch):
    transaction = SimpleNamespace(transfer_id=12, category_id=3)
    monkeypatch.setattr(
        transaction_service,
        "get_transaction",
        lambda *_args: transaction,
    )
    db = Mock()

    with pytest.raises(TransferTransactionCategoryImmutable):
        transaction_service.update_transaction(
            db,
            user_id=1,
            account_id=2,
            transaction_id=4,
            userdata=TransactionUpdate(category_id=9),
        )

    db.commit.assert_not_called()


def test_transfer_transaction_cannot_be_updated_individually(monkeypatch):
    transaction = SimpleNamespace(transfer_id=12, category_id=3)
    monkeypatch.setattr(
        transaction_service,
        "get_transaction",
        lambda *_args: transaction,
    )
    db = Mock()

    with pytest.raises(TransferTransactionCannotBeUpdated):
        transaction_service.update_transaction(
            db,
            user_id=1,
            account_id=2,
            transaction_id=4,
            userdata=TransactionUpdate(amount=Decimal("100.00")),
        )

    db.commit.assert_not_called()


def test_transfer_transaction_cannot_be_deleted_individually():
    transaction = SimpleNamespace(transfer_id=12)
    db = Mock()
    db.scalars.return_value.one_or_none.return_value = transaction

    with pytest.raises(TransferTransactionCannotBeDeleted):
        transaction_service.delete_transaction(
            db,
            user_id=1,
            account_id=2,
            transaction_id=4,
        )

    db.delete.assert_not_called()
    db.commit.assert_not_called()
