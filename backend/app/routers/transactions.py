"""Transaction read endpoints for the admin dashboard."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..auth import get_current_user, REFUND_PERMISSION
from .. import models, schemas
from ..services import refund_service

router = APIRouter(prefix="/api/admin", tags=["transactions"])


@router.get("/me", response_model=schemas.CurrentUser)
def get_me(user: models.User = Depends(get_current_user)):
    return schemas.CurrentUser(
        id=user.id,
        name=user.name,
        role=user.role,
        permissions=user.permissions or [],
        can_refund=user.has_permission(REFUND_PERMISSION),
    )


@router.get("/transactions", response_model=list[schemas.TransactionDetail])
def list_transactions(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Only return transactions within the admin's merchant scope.
    query = db.query(models.Transaction)
    txns = [t for t in query.all() if user.can_access_merchant(t.merchant_id)]
    return [_to_detail(db, t) for t in txns]


@router.get("/transactions/{transaction_id}", response_model=schemas.TransactionDetail)
def get_transaction(
    transaction_id: str,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    txn = db.get(models.Transaction, transaction_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if not user.can_access_merchant(txn.merchant_id):
        # Do not leak existence detail beyond a generic 403.
        raise HTTPException(status_code=403, detail="Transaction is outside your merchant scope")
    return _to_detail(db, txn)


def _to_detail(db: Session, txn: models.Transaction) -> schemas.TransactionDetail:
    already = refund_service.total_refunded(db, txn.transaction_id)
    remaining = max(txn.amount - already, 0)
    eligible, reason = refund_service.eligibility(txn, already)

    refunds = (
        db.query(models.Refund)
        .filter(models.Refund.transaction_id == txn.transaction_id)
        .order_by(models.Refund.created_at.desc())
        .all()
    )
    history = [
        schemas.RefundHistoryItem(
            refund_id=r.refund_id,
            amount=r.amount,
            currency=r.currency,
            status=r.status,
            reason=r.reason,
            created_by=r.created_by,
            created_at=r.created_at,
        )
        for r in refunds
    ]

    return schemas.TransactionDetail(
        transaction_id=txn.transaction_id,
        user_id=schemas.mask_id(txn.user_id),     # PII masked in API output
        merchant_id=txn.merchant_id,
        amount=txn.amount,
        currency=txn.currency,
        status=txn.status,
        payment_method=txn.payment_method,
        created_at=txn.created_at,
        total_refunded=already,
        remaining_refundable=remaining,
        refund_eligible=eligible,
        refund_block_reason=reason,
        refunds=history,
    )
