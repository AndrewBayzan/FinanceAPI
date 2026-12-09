from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user

from app.models.users import User
from app.exceptions.account import AccountNotFound

from app.schemas.account import (
    AccountCreate,
    AccountUpdate,
    AccountResponse,
    AccountBalanceResponse
)

from app.services.accounts import (
    get_accounts,
    get_account,
    get_account_balances,
    create_account,
    update_account,
    delete_account
)

router = APIRouter(prefix="/accounts", tags=["Accounts"])

@router.get(
    "/balances",
    response_model=list[AccountBalanceResponse],
)
def accounts_balances(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    return get_account_balances(db, current_user.id)

@router.get(
    "/",
    response_model=list[AccountResponse])
def accounts_get(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    return get_accounts(db, current_user.id)


@router.get(
    "/{account_id}",
    response_model=AccountResponse
)
def account_get(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ):
    return get_account(db, current_user.id, account_id)

@router.post(
    "/",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED
)
def account_create(
    userdata: AccountCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)               
    ):
    return create_account(db, userdata, current_user.id)

@router.patch(
    "/{account_id}",
    response_model=AccountResponse,
)
def account_update(
    account_id: int,
    userdata: AccountUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) 
    ):
    return update_account(db, current_user.id, account_id, userdata)

@router.delete(
    "/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def account_delete(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    try:
        delete_account(db, current_user.id, account_id)
    except AccountNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        )