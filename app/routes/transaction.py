from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user

from app.models import User

from app.schemas.transaction import TransactionCreate, TransactionUpdate, TransactionResponse

from app.services.transactions import (
    get_transactions,
    get_transaction,
    create_transaction_service,
    update_transaction,
    delete_transaction
)

from app.exceptions.transaction import (
    TransactionNotFound,
    TransferTransactionCategoryImmutable,
    TransferTransactionCannotBeUpdated,
    TransferTransactionCannotBeDeleted,
)


router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.get(
    "/",
    response_model=list[TransactionResponse]
    )
def transactions_get(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_transactions(db, current_user.id, account_id)


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse
)
def transaction_get(
    account_id: int,
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return get_transaction(db, current_user.id, account_id, transaction_id)
    except TransactionNotFound:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

@router.post(
    "/",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED
    )
def transaction_create(
    account_id: int,
    userdata: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
  
    return create_transaction_service(db, current_user.id, account_id, userdata)
  

@router.patch(
    "/{transaction_id}",
    response_model=TransactionResponse
)
def transaction_update(
    account_id: int,
    transaction_id: int,
    userdata: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    try:
        return update_transaction(db, current_user.id, account_id, transaction_id, userdata)
    except TransactionNotFound:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )
    except TransferTransactionCategoryImmutable:
        raise HTTPException(
            status_code=400,
            detail="Transfer transaction category cannot be changed"
        )
    except TransferTransactionCannotBeUpdated:
        raise HTTPException(
            status_code=400,
            detail="Update the transfer instead of an individual transfer transaction"
        )

@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT
    )
def transaction_delete(
    transaction_id: int,
    account_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        delete_transaction(db, current_user.id, account_id, transaction_id)
    except TransactionNotFound:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )
    except TransferTransactionCannotBeDeleted:
        raise HTTPException(
            status_code=400,
            detail="Delete the transfer instead of an individual transfer transaction"
        )