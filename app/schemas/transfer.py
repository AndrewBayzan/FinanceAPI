from decimal import Decimal
from pydantic import BaseModel, Field

from app.enums.transfer import CommissionSource

class TransferCreate(BaseModel):
    source_account_id: int
    destination_account_id: int
    transfer_amount: Decimal = Field(gt=0)
    commission: Decimal = Field(default=Decimal("0.00"), ge=0)
    commission_source: CommissionSource | None = None

class TransferUpdate(BaseModel):
    source_account_id: int | None = None
    destination_account_id: int | None = None
    transfer_amount: Decimal | None = Field(default=None, gt=0)
    commission: Decimal | None = Field(default=None, ge=0)
    commission_source: CommissionSource | None = None

class TransferResponse(BaseModel):
    source_account_id: int
    destination_account_id: int
    transfer_amount: Decimal
    commission: Decimal 
    commission_source: CommissionSource | None 
