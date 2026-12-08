from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.dependencies.auth import get_current_user

from app.models import User

from app.exceptions.transfer import TransferNotFound, InvalidTransferError, DestinationAccountNotFound, InvalidCommissionError, SourceAccountNotFound

from app.schemas.transfer import TransferCreate, TransferResponse, TransferUpdate

from app.services.transfer import (
    create_transfer,
    get_transfers,
    get_transfer,
    update_transfer,
    delete_transfer
)

router = APIRouter(prefix="/transfers", tags=["Transfers"])

@router.get(
        "/{transfer_id}",
        response_model=TransferResponse
)
def transfer_get(
    transfer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    try:
        return get_transfer(db, current_user.id, transfer_id)
    except TransferNotFound:
        raise HTTPException(status_code=404, detail="Transfer not found")

@router.get(
        "/",
        response_model=list[TransferResponse]
)
def transfers_get(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_transfers(db, current_user.id)

@router.post(
    "/",
    response_model=TransferResponse,
    status_code=status.HTTP_201_CREATED
)
def transfer_create(
    userdata: TransferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return create_transfer(db, current_user.id, userdata)
    except DestinationAccountNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination account not found"
        )

    except SourceAccountNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source account not found"
        )

    except InvalidTransferError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid transfer"
        )

    except InvalidCommissionError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid commission"
        )


@router.patch(
    "/{transfer_id}",
    response_model=TransferResponse,
    status_code=status.HTTP_200_OK
)
def transfer_update(
    transfer_id: int,
    userdata: TransferUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return update_transfer(db, current_user.id, transfer_id, userdata)
    except DestinationAccountNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination account not found"
        )

    except InvalidTransferError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid transfer"
        )

    except InvalidCommissionError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid commission"
        )

    except TransferNotFound:
        raise HTTPException(status_code=404, detail="Transfer not found")

    except SourceAccountNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source account not found"
        )

@router.delete(
    "/{transfer_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def transfer_delete(
    transfer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        delete_transfer(db, current_user.id, transfer_id)
    except TransferNotFound:
        raise HTTPException(status_code=404, detail="Transfer not found")

