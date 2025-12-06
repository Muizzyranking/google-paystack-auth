from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.core.schema import APIResponse
from typing import List


class PaymentInitiate(BaseModel):
    amount: int


class PaymentResponseData(BaseModel):
    reference: str
    authorization_url: str


class PaymentResponse(APIResponse[PaymentResponseData]):
    pass


class TransactionResponseData(BaseModel):
    id: UUID
    reference: str
    amount: int
    status: str
    model_config = ConfigDict(from_attributes=True)


class TransactionResponse(APIResponse[List[TransactionResponseData]]):
    pass
