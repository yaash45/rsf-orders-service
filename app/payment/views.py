from typing import Annotated

from fastapi import Depends
from fastapi.routing import APIRouter
from sqlalchemy.orm import Session

from app.db import get_db
from app.payment.adapters import PaymentSqlAdapter
from app.payment.service import PaymentService

router_v0 = APIRouter(prefix="/v0")


def get_payment_service(
    db: Annotated[Session, Depends(get_db)],
) -> PaymentService:
    return PaymentService(port=PaymentSqlAdapter(db=db))
