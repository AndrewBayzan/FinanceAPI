from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.transfers import Transfer
from app.models.accounts import Account
from app.schemas.transfer import TransferCreate, TransferUpdate
from app.enums.transfer import CommissionSource
from app.exceptions.transfer import TransferNotFound, SourceAccountNotFound, DestinationAccountNotFound, InvalidCommissionError, InvalidTransferError
from app.exceptions.account import AccountNotFound


def create_transfer(
        db: Session,
        user_id: int,

        userdata: TransferCreate
):
    source_account = db.scalars(select(Account).where(Account.id == userdata.source_account_id, Account.user_id == user_id)).one_or_none()
    destination_account = db.scalars(select(Account).where(Account.id == userdata.destination_account_id, Account.user_id == user_id)).one_or_none()

    if not source_account:
        raise SourceAccountNotFound

    if not destination_account:
        raise DestinationAccountNotFound

    if source_account == destination_account:
        raise InvalidTransferError

    if userdata.commission > 0 and userdata.commission_source is None:
        raise InvalidCommissionError

    if userdata.commission == 0 and userdata.commission_source is not None:
        raise InvalidCommissionError

    
    transfer = Transfer(
        user_id=user_id,
        source_account_id=userdata.source_account_id,
        destination_account_id=userdata.destination_account_id,
        transfer_amount=userdata.transfer_amount,
        commission=userdata.commission,
        commission_source=userdata.commission_source
    )
    try:
        db.add(transfer)
        db.commit()
        db.refresh(transfer)
    except SQLAlchemyError:
        db.rollback()
        raise

    return transfer

def get_transfers(
        db: Session,
        user_id: int
):
    transfers = db.scalars(select(Transfer).where(Transfer.user_id == user_id)).all()

    return transfers

def get_transfer(
        db: Session,
        user_id: int,
        transfer_id: int
):
    transfer = db.scalars(select(Transfer).where(Transfer.user_id == user_id, Transfer.id == transfer_id)).one_or_none()

    if not transfer:
        raise TransferNotFound

    return transfer

def update_transfer(
        db: Session,
        user_id: int,
        transfer_id: int,
        userdata: TransferUpdate      
):
    transfer = db.scalars(select(Transfer).where(Transfer.user_id == user_id, Transfer.id == transfer_id)).one_or_none()

    if not transfer:
        raise TransferNotFound


    update_data = userdata.model_dump(exclude_unset=True)

    new_commission = update_data.get("commission", transfer.commission)
    new_commission_source = update_data.get("commission_source", transfer.commission_source)

    if new_commission > 0 and new_commission_source is None:
        raise InvalidCommissionError

    if new_commission == 0 and new_commission_source is not None:
        raise InvalidCommissionError

    new_source_account_id = update_data.get(
        "source_account_id",
        transfer.source_account_id
    )

    new_destination_account_id = update_data.get(
        "destination_account_id",
        transfer.destination_account_id
    )

    if new_source_account_id == new_destination_account_id:
        raise InvalidTransferError

    source_account = db.scalars(
        select(Account).where(
            Account.id == new_source_account_id,
            Account.user_id == user_id
        )
    ).one_or_none()

    destination_account = db.scalars(
        select(Account).where(
            Account.id == new_destination_account_id,
            Account.user_id == user_id
        )
    ).one_or_none()

    if not source_account:
        raise SourceAccountNotFound

    if not destination_account:
        raise DestinationAccountNotFound

    for key, value in update_data.items():
        setattr(transfer, key, value)

    try:
        db.commit()
        db.refresh(transfer)
    except SQLAlchemyError:
        db.rollback()
        raise

    return transfer

def delete_transfer(
        db: Session,
        user_id: int,
        transfer_id: int
):
    transfer = db.scalars(select(Transfer).where(Transfer.user_id == user_id, Transfer.id == transfer_id)).one_or_none()

    if not transfer:
        raise TransferNotFound

    try:
        db.delete(transfer)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise