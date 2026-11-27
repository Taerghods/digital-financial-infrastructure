from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    tx_hash: str = Field(min_length=4, max_length=128)
    asset: str
    sender: str
    receiver: str
    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class WalletCreate(BaseModel):
    wallet_id: str
    owner: str


class TransferRequest(BaseModel):
    operation_id: str = Field(min_length=1, max_length=128)
    sender_wallet: str = Field(min_length=1, max_length=128)
    receiver_wallet: str = Field(min_length=1, max_length=128)
    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class PaymentEventCreate(BaseModel):
    event_id: str
    payment_reference: str
    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class SecurityEventCreate(BaseModel):
    actor: str
    action: str
    severity: Literal["low", "medium", "high"]
    detail: str = ""


class DocumentCreate(BaseModel):
    title: str
    content: str
    category: str = "general"
