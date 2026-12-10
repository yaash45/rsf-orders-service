from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID as py_UUID

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.bill.adapters.sql import Bill
from app.core.exceptions import EntityNotFoundError
from app.db import BaseSchema
from app.payment.domain.models import PaymentCreate, PaymentPublic
from app.payment.domain.port import PaymentPort


class Payment(BaseSchema):
    """
    Schema representing the payments made towards an order.

    Each bill can be paid in multiple installments.
    """

    __tablename__ = "payments"

    # the amount paid in this single payment
    amount: Mapped[float] = mapped_column(Float, nullable=False)

    # payment method name
    method: Mapped[str] = mapped_column(String(15), nullable=False)

    # the bill that this payment was made towards
    bill_id: Mapped[py_UUID] = mapped_column(ForeignKey("bills.id"))


@dataclass
class PaymentSqlAdapter(PaymentPort):
    db: Session

    def fetch_one(self, payment_id: py_UUID) -> PaymentPublic | None:
        payment = self.db.get(Payment, payment_id)
        return PaymentPublic.model_validate(payment) if payment is not None else None

    def record_payment(self, request: PaymentCreate) -> PaymentPublic:
        bill: Bill | None = self.db.get(Bill, request.bill_id)

        if bill is None:
            raise EntityNotFoundError.from_id("Bill", request.bill_id)

        new_payment: PaymentPublic = PaymentPublic(**request.model_dump())

        db_payment = Payment(
            id=new_payment.id,
            created=new_payment.created,
            modified=new_payment.modified,
            amount=request.amount,
            method=request.method.value,
            bill_id=request.bill_id,
        )

        self.db.add(db_payment)
        bill.payments.append(db_payment)

        # check and update bill paid status
        remaining_amount = bill.amount - new_payment.amount

        if remaining_amount <= 0.0:
            bill.paid = True
        else:
            # if a refund was issued, bill may no longer be paid
            bill.paid = False

        bill.modified = datetime.now(tz=UTC)

        self.db.commit()

        return new_payment
