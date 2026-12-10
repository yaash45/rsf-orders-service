from dataclasses import dataclass

from app.bill.domain.models import BillCreate, BillPublic
from app.bill.domain.port import BillPort
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class BillService:
    """
    Service meant for bill management
    """

    port: BillPort

    def issue_bill(self, request: BillCreate) -> BillPublic:
        return self.port.create_bill(request)
