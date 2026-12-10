from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.services.transfer as transfer_service
from app.enums.transfer import CommissionSource
from app.exceptions.transfer import InvalidTransferError
from app.schemas.transfer import TransferCreate, TransferUpdate


def test_create_transfer_does_not_make_source_balance_negative(monkeypatch):
    source_account = SimpleNamespace(id=2)
    destination_account = SimpleNamespace(id=3)
    db = Mock()
    query_result = Mock()
    query_result.one_or_none.side_effect = [
        source_account,
        destination_account,
    ]
    db.scalars.return_value = query_result
    monkeypatch.setattr(
        transfer_service,
        "get_account_balances",
        lambda *_args: [
            {"id": 2, "balance": Decimal("99.99")},
            {"id": 3, "balance": Decimal("0.00")},
        ],
    )

    with pytest.raises(InvalidTransferError):
        transfer_service.create_transfer(
            db,
            user_id=1,
            userdata=TransferCreate(
                source_account_id=2,
                destination_account_id=3,
                transfer_amount=Decimal("100.00"),
            ),
        )

    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_update_transfer_does_not_make_source_balance_negative(monkeypatch):
    transfer = SimpleNamespace(
        id=4,
        source_account_id=2,
        destination_account_id=3,
        transfer_amount=Decimal("900.00"),
        commission=Decimal("0.00"),
        commission_source=None,
    )
    outgoing_transaction = SimpleNamespace(
        account_id=2,
        amount=Decimal("900.00"),
        description="Outgoing Transfer",
    )
    incoming_transaction = SimpleNamespace(
        account_id=3,
        amount=Decimal("900.00"),
        description="Incoming Transfer",
    )
    db = Mock()
    query_result = Mock()
    query_result.one_or_none.return_value = transfer
    query_result.all.return_value = [
        outgoing_transaction,
        incoming_transaction,
    ]
    db.scalars.return_value = query_result
    monkeypatch.setattr(
        transfer_service,
        "get_account_balances",
        lambda *_args: [
            {"id": 2, "balance": Decimal("100.00")},
            {"id": 3, "balance": Decimal("500.00")},
        ],
    )

    with pytest.raises(InvalidTransferError):
        transfer_service.update_transfer(
            db,
            user_id=1,
            transfer_id=4,
            userdata=TransferUpdate(transfer_amount=Decimal("1001.00")),
        )

    db.commit.assert_not_called()
    assert transfer.transfer_amount == Decimal("900.00")
    assert outgoing_transaction.amount == Decimal("900.00")

    updated_transfer = transfer_service.update_transfer(
        db,
        user_id=1,
        transfer_id=4,
        userdata=TransferUpdate(transfer_amount=Decimal("1000.00")),
    )

    db.commit.assert_called_once()
    assert updated_transfer.transfer_amount == Decimal("1000.00")
    assert outgoing_transaction.amount == Decimal("1000.00")
    assert incoming_transaction.amount == Decimal("1000.00")


def test_update_transfer_reconciles_source_commission(monkeypatch):
    transfer = SimpleNamespace(
        id=4,
        source_account_id=2,
        destination_account_id=3,
        transfer_amount=Decimal("900.00"),
        commission=Decimal("10.00"),
        commission_source=CommissionSource.SOURCE,
    )
    outgoing_transaction = SimpleNamespace(
        account_id=2,
        amount=Decimal("900.00"),
        description="Outgoing Transfer",
    )
    incoming_transaction = SimpleNamespace(
        account_id=3,
        amount=Decimal("900.00"),
        description="Incoming Transfer",
    )
    commission_transaction = SimpleNamespace(
        account_id=2,
        amount=Decimal("10.00"),
        description="Transfer commission",
    )
    db = Mock()
    query_result = Mock()
    query_result.one_or_none.return_value = transfer
    query_result.all.return_value = [
        outgoing_transaction,
        incoming_transaction,
        commission_transaction,
    ]
    db.scalars.return_value = query_result
    monkeypatch.setattr(
        transfer_service,
        "get_account_balances",
        lambda *_args: [
            {"id": 2, "balance": Decimal("90.00")},
            {"id": 3, "balance": Decimal("1900.00")},
        ],
    )

    updated_transfer = transfer_service.update_transfer(
        db,
        user_id=1,
        transfer_id=4,
        userdata=TransferUpdate(
            transfer_amount=Decimal("1000.00"),
            commission=Decimal("0.00"),
            commission_source=None,
        ),
    )

    assert updated_transfer.transfer_amount == Decimal("1000.00")
    assert outgoing_transaction.amount == Decimal("1000.00")
    assert incoming_transaction.amount == Decimal("1000.00")
    db.delete.assert_called_once_with(commission_transaction)
