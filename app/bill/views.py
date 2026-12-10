from typing import Annotated

from fastapi import Depends
from fastapi.routing import APIRouter
from sqlalchemy.orm import Session

from app.bill.adapters import BillSqlAdapter
from app.bill.domain.models import BillCreate, BillPublic
from app.bill.service import BillService
from app.db import get_db

router_v0 = APIRouter(prefix="/v0")


def get_bill_service(
    db: Annotated[Session, Depends(get_db)],
) -> BillService:
    return BillService(port=BillSqlAdapter(db=db))


@router_v0.post("/bills/")
def issue_bill(
    request: BillCreate,
    service: Annotated[BillService, Depends(get_bill_service)],
) -> BillPublic:
    return service.issue_bill(request=request)
