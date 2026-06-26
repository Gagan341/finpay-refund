"""Pydantic request/response schemas and PII masking helpers."""
import datetime as dt
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


def mask_id(value: str, keep: int = 4) -> str:
    """Mask all but the last `keep` characters: USER-501 -> ****-501."""
    if not value:
        return value
    if len(value) <= keep:
        return "*" * len(value)
    return "*" * (len(value) - keep) + value[-keep:]


class RefundCreateRequest(BaseModel):
    amount: int = Field(..., description="Refund amount in rupees")
    reason: str = Field(..., min_length=1, max_length=500)

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v):
        if v <= 0:
            raise ValueError("amount must be greater than 0")
        return v

    @field_validator("reason")
    @classmethod
    def reason_not_blank(cls, v):
        if not v.strip():
            raise ValueError("reason must not be blank")
        return v.strip()


class RefundResponse(BaseModel):
    refund_id: str
    transaction_id: str
    amount: int
    currency: str
    status: str
    created_at: dt.datetime


class RefundHistoryItem(BaseModel):
    refund_id: str
    amount: int
    currency: str
    status: str
    reason: str
    created_by: str
    created_at: dt.datetime


class TransactionDetail(BaseModel):
    transaction_id: str
    user_id: str            # masked before returning
    merchant_id: str
    amount: int
    currency: str
    status: str
    payment_method: str
    created_at: dt.datetime
    total_refunded: int
    remaining_refundable: int
    refund_eligible: bool
    refund_block_reason: Optional[str] = None
    refunds: List[RefundHistoryItem] = []


class CurrentUser(BaseModel):
    id: str
    name: str
    role: str
    permissions: List[str]
    can_refund: bool


class ErrorResponse(BaseModel):
    error: str
    code: str
