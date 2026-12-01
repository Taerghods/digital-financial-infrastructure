from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InputModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class TransactionCreate(InputModel):
    tx_hash: str = Field(min_length=4, max_length=128)
    asset: str = Field(min_length=2, max_length=20)
    sender: str = Field(min_length=1, max_length=256)
    receiver: str = Field(min_length=1, max_length=256)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)


class WalletCreate(InputModel):
    wallet_id: str = Field(min_length=1, max_length=128)
    owner: str = Field(min_length=1, max_length=256)


class TransferRequest(InputModel):
    operation_id: str = Field(min_length=1, max_length=128)
    sender_wallet: str = Field(min_length=1, max_length=128)
    receiver_wallet: str = Field(min_length=1, max_length=128)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)


class PaymentEventCreate(InputModel):
    event_id: str = Field(min_length=1, max_length=128)
    payment_reference: str = Field(min_length=1, max_length=128)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)


class SecurityEventCreate(InputModel):
    actor: str = Field(min_length=1, max_length=128)
    action: str = Field(min_length=1, max_length=128)
    severity: Literal["low", "medium", "high"]
    detail: str = Field(default="", max_length=2000)


class DocumentCreate(InputModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=20000)
    category: str = Field(default="general", min_length=1, max_length=80)
