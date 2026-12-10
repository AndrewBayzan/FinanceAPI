from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.transfers import Transfer
from app.models.accounts import Account
from app.models.categories import Category
from app.models.transactions import Transaction
from app.schemas.transfer import TransferCreate, TransferUpdate
from app.schemas.transaction import TransactionCreate
from app.enums.transfer import CommissionSource
from app.enums.transaction import TransactionType
from app.exceptions.transfer import TransferNotFound, SourceAccountNotFound, DestinationAccountNotFound, InvalidCommissionError, InvalidTransferError
from app.exceptions.account import AccountNotFound
from app.exceptions.category import CommissionCategoryNotFound, CategoryNotFound
from app.services.accounts import get_account_balances
from app.services.transactions import create_transaction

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

    if userdata.source_account_id == userdata.destination_account_id:
        raise InvalidTransferError

    if userdata.commission > 0 and userdata.commission_source is None:
        raise InvalidCommissionError

    if userdata.commission == 0 and userdata.commission_source is not None:
        raise InvalidCommissionError

    balances = {
        account_balance["id"]: account_balance["balance"]
        for account_balance in get_account_balances(db, user_id)
    }
    source_balance = balances.get(source_account.id)
    destination_balance = balances.get(destination_account.id)
    if source_balance is None:
        raise SourceAccountNotFound
    if destination_balance is None:
        raise DestinationAccountNotFound

    source_commission = (
        userdata.commission
        if userdata.commission_source == CommissionSource.SOURCE
        else 0
    )
    destination_commission = (
        userdata.commission
        if userdata.commission_source == CommissionSource.DESTINATION
        else 0
    )
    if (
        source_balance - userdata.transfer_amount - source_commission < 0
        or destination_balance + userdata.transfer_amount - destination_commission < 0
    ):
        raise InvalidTransferError

    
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
        db.flush()

        if userdata.commission > 0:
            if transfer.commission_source == CommissionSource.SOURCE:
                account_id = transfer.source_account_id
            else:
                account_id = transfer.destination_account_id
            category = db.scalars(select(Category).where(Category.user_id.is_(None), Category.name == "Commission", Category.type == TransactionType.EXPENSE)).one_or_none()
            if not category:
                raise CommissionCategoryNotFound
            
            transaction_data = TransactionCreate(
                type=TransactionType.EXPENSE,
                category_id=category.id,
                amount=userdata.commission,
                description="Transfer commission"
            )
            commission_transaction = create_transaction(db, user_id, account_id, transaction_data, transfer_id=transfer.id)
        
        category = db.scalars(select(Category).where(Category.user_id.is_(None), Category.name == "Income transfer", Category.type == TransactionType.INCOME)).one_or_none()
        if not category:
            raise CategoryNotFound
        
        destination_transaction_data = TransactionCreate(
                type=TransactionType.INCOME,
                category_id=category.id,
                amount=userdata.transfer_amount,
                description="Incoming Transfer"
        )
        create_transaction(db, user_id, userdata.destination_account_id, destination_transaction_data, transfer_id=transfer.id)

        category = db.scalars(select(Category).where(Category.user_id.is_(None), Category.name == "Outgoing transfer", Category.type == TransactionType.EXPENSE)).one_or_none()
        if not category:
            raise CategoryNotFound
        source_transaction_data = TransactionCreate(
                type=TransactionType.EXPENSE,
                category_id=category.id,
                amount=userdata.transfer_amount,
                description="Outgoing Transfer"
        )
        create_transaction(db, user_id, userdata.source_account_id, source_transaction_data, transfer_id=transfer.id)


        db.commit()
        db.refresh(transfer)
    except Exception:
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
    transfer = db.scalars(
        select(Transfer).where(
            Transfer.user_id == user_id,
            Transfer.id == transfer_id
        )
    ).one_or_none()

    if not transfer:
        raise TransferNotFound

    update_data = userdata.model_dump(exclude_unset=True)
    if (
        update_data.get("transfer_amount", transfer.transfer_amount) is None
        or update_data.get("commission", transfer.commission) is None
    ):
        raise InvalidTransferError

    transactions = db.scalars(
        select(Transaction).where(
            Transaction.user_id == user_id,
            Transaction.transfer_id == transfer.id
        )
    ).all()

    commission_transaction = next(
        (t for t in transactions if t.description == "Transfer commission"),
        None
    )
    transfer_transactions = [
        t for t in transactions if t is not commission_transaction
    ]
    outgoing_transaction = next(
        (t for t in transfer_transactions
         if t.account_id == transfer.source_account_id),
        None
    )

    incoming_transaction = next(
        (t for t in transfer_transactions
         if t.account_id == transfer.destination_account_id),
        None
    )

    if not outgoing_transaction or not incoming_transaction:
        raise InvalidTransferError

    new_transfer_amount = update_data.get(
        "transfer_amount",
        transfer.transfer_amount
    )
    new_commission = update_data.get("commission", transfer.commission)
    new_commission_source = update_data.get(
        "commission_source",
        transfer.commission_source
    )
    if (
        (new_commission > 0 and new_commission_source is None)
        or (new_commission == 0 and new_commission_source is not None)
    ):
        raise InvalidCommissionError

    new_outgoing_amount = new_transfer_amount
    new_source_commission = (
        new_commission
        if new_commission_source == CommissionSource.SOURCE
        else 0
    )
    new_destination_commission = (
        new_commission
        if new_commission_source == CommissionSource.DESTINATION
        else 0
    )

    balances = {
        account_balance["id"]: account_balance["balance"]
        for account_balance in get_account_balances(db, user_id)
    }
    source_balance = balances.get(transfer.source_account_id)
    if source_balance is None:
        raise SourceAccountNotFound

    destination_balance = balances.get(transfer.destination_account_id)
    if destination_balance is None:
        raise DestinationAccountNotFound

    old_source_commission = (
        commission_transaction.amount
        if commission_transaction
        and transfer.commission_source == CommissionSource.SOURCE
        else 0
    )
    old_destination_commission = (
        commission_transaction.amount
        if commission_transaction
        and transfer.commission_source == CommissionSource.DESTINATION
        else 0
    )
    if (
        source_balance
        + outgoing_transaction.amount
        + old_source_commission
        - new_outgoing_amount
        - new_source_commission < 0
        or destination_balance
        - incoming_transaction.amount
        + old_destination_commission
        + new_transfer_amount
        - new_destination_commission < 0
    ):
        raise InvalidTransferError

    commission_category = None
    if new_commission and commission_transaction is None:
        commission_category = db.scalars(
            select(Category).where(
                Category.user_id.is_(None),
                Category.name == "Commission",
                Category.type == TransactionType.EXPENSE
            )
        ).one_or_none()
        if not commission_category:
            raise CommissionCategoryNotFound

    try:
        for key, value in update_data.items():
            setattr(transfer, key, value)

        outgoing_transaction.amount = new_outgoing_amount
        incoming_transaction.amount = transfer.transfer_amount

        if new_commission:
            if commission_transaction is None:
                if commission_category is None:
                    raise CommissionCategoryNotFound
                commission_transaction = create_transaction(
                    db,
                    user_id,
                    (
                        transfer.source_account_id
                        if new_commission_source == CommissionSource.SOURCE
                        else transfer.destination_account_id
                    ),
                    TransactionCreate(
                        type=TransactionType.EXPENSE,
                        category_id=commission_category.id,
                        amount=new_commission,
                        description="Transfer commission"
                    ),
                    transfer_id=transfer.id
                )
            else:
                commission_transaction.account_id = (
                    transfer.source_account_id
                    if new_commission_source == CommissionSource.SOURCE
                    else transfer.destination_account_id
                )
                commission_transaction.amount = new_commission
        elif commission_transaction:
            db.delete(commission_transaction)

        db.commit()
        db.refresh(transfer)

    except Exception:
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
        db.execute(
            delete(Transaction).where(
                Transaction.user_id == user_id,
                Transaction.transfer_id == transfer_id,
            )
        )
        db.delete(transfer)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise