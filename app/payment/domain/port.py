from typing import Protocol
from uuid import UUID

from app.payment.domain.models import PaymentCreate, PaymentPublic


class PaymentPort(Protocol):
    def fetch_one(self, payment_id: UUID) -> PaymentPublic | None: ...

    def record_payment(self, request: PaymentCreate) -> PaymentPublic: ...
