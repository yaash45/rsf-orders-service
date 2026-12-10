from dataclasses import dataclass
from uuid import UUID

from app.payment.domain.models import PaymentCreate, PaymentPublic
from app.payment.domain.port import PaymentPort


@dataclass
class PaymentService:
    port: PaymentPort

    def get_payments(self, payment_id: UUID) -> PaymentPublic | None:
        return self.port.fetch_one(payment_id=payment_id)

    def make_payment(self, request: PaymentCreate) -> PaymentPublic:
        return self.port.record_payment(request=request)
