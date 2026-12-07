from decimal import Decimal
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict

from app.models.transactions import TransactionType


class TransactionCreate(BaseModel):
    category_id: int 
    type: TransactionType
    amount: Decimal = Field(gt=0)
    description: str = Field(min_length=0, max_length=100)

class TransactionUpdate(BaseModel):
    category_id: int | None = None
    type: TransactionType | None = None
    amount: Decimal | None = Field(default=None, ge=0)
    description: str | None = Field(default=None, min_length=0, max_length=100)

class TransactionResponse(BaseModel):
    id: int
    account_id: int
    category_id: int
    type: TransactionType
    amount: Decimal
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)