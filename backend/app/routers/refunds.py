"""Refund creation endpoint."""
from fastapi import APIRouter, Depends, Header, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..auth import require_refund_permission
from .. import models, schemas
from ..services import refund_service
from ..services.refund_service import RefundError

router = APIRouter(prefix="/api/admin", tags=["refunds"])


@router.post("/transactions/{transaction_id}/refunds")
def create_refund(
    transaction_id: str,
    body: schemas.RefundCreateRequest,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user: models.User = Depends(require_refund_permission),
    db: Session = Depends(get_db),
):
    try:
        result, status_code = refund_service.create_refund(
            db=db,
            user=user,
            transaction_id=transaction_id,
            amount=body.amount,
            reason=body.reason,
            idempotency_key=idempotency_key,
        )
    except RefundError as e:
        return JSONResponse(
            status_code=e.status_code,
            content={"error": e.message, "code": e.code},
        )

    return JSONResponse(status_code=status_code, content=result)
