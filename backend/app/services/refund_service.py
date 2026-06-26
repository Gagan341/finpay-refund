"""
Refund service — the single place where all refund business rules live.

Every rule from the assessment is enforced HERE on the backend. The frontend
may mirror some checks for UX, but the backend is authoritative.

Concurrency model (see docs/IDEMPOTENCY_CONCURRENCY.md):
  - A per-transaction application lock serializes refunds for the same
    transaction within this process.
  - `with_for_update()` takes a real row lock on Postgres/MySQL (no-op on SQLite).
  - The refund-total invariant is re-checked *inside* the lock, after summing
    existing refunds, so two concurrent refunds can never over-refund.
"""
import hashlib
import json
import secrets
import threading
from collections import defaultdict
from typing import Optional, Tuple

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .. import models

# Refund statuses that count against the refundable balance.
COUNTED_STATUSES = ("PENDING", "SUCCESS")

# Per-transaction locks. defaultdict so each transaction id gets its own lock.
_tx_locks_guard = threading.Lock()
_tx_locks = defaultdict(threading.Lock)


class RefundError(Exception):
    """Domain error carrying an HTTP status, machine code and message."""
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


def _lock_for(transaction_id: str) -> threading.Lock:
    with _tx_locks_guard:
        return _tx_locks[transaction_id]


def _hash_payload(transaction_id: str, amount: int, reason: str) -> str:
    normalized = json.dumps(
        {"transaction_id": transaction_id, "amount": amount, "reason": reason},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(normalized.encode()).hexdigest()


def _new_refund_id() -> str:
    return "REF-" + secrets.token_hex(4).upper()


def total_refunded(db: Session, transaction_id: str) -> int:
    refunds = (
        db.query(models.Refund)
        .filter(models.Refund.transaction_id == transaction_id)
        .filter(models.Refund.status.in_(COUNTED_STATUSES))
        .all()
    )
    return sum(r.amount for r in refunds)


def eligibility(transaction: models.Transaction, already_refunded: int) -> Tuple[bool, Optional[str]]:
    """Return (eligible, block_reason) for the UI and for guarding the API."""
    if transaction.status != "SUCCESS":
        return False, f"Transaction status is {transaction.status}; only SUCCESS can be refunded"
    if transaction.currency != "INR":
        return False, f"Currency {transaction.currency} is not supported (INR only)"
    if already_refunded >= transaction.amount:
        return False, "Transaction is already fully refunded"
    return True, None


def _audit(db: Session, actor: str, outcome: str, detail: str,
           transaction_id: Optional[str] = None, refund_id: Optional[str] = None):
    db.add(models.AuditLog(
        actor_user_id=actor,
        action="REFUND_ATTEMPT",
        transaction_id=transaction_id,
        refund_id=refund_id,
        outcome=outcome,
        detail=detail,
    ))


def create_refund(
    db: Session,
    user: models.User,
    transaction_id: str,
    amount: int,
    reason: str,
    idempotency_key: Optional[str],
) -> Tuple[dict, int]:
    """
    Returns (response_body, http_status_code).
    Raises RefundError for any rule violation (the router converts it to JSON).
    """
    request_hash = _hash_payload(transaction_id, amount, reason)

    # ---- Idempotency replay/conflict check (before doing any work) ----
    if idempotency_key:
        existing = db.get(models.IdempotencyKey, idempotency_key)
        if existing:
            if existing.request_hash == request_hash:
                # Same key + same payload -> return the original response.
                _audit(db, user.id, "DUPLICATE",
                       f"Idempotency replay for key {idempotency_key}",
                       transaction_id=transaction_id)
                db.commit()
                return existing.response_json, existing.status_code
            # Same key + different payload -> conflict.
            _audit(db, user.id, "CONFLICT",
                   f"Idempotency key {idempotency_key} reused with different payload",
                   transaction_id=transaction_id)
            db.commit()
            raise RefundError(409, "IDEMPOTENCY_CONFLICT",
                              "Idempotency-Key already used with a different payload")

    # ---- Serialize all refund work for this transaction ----
    with _lock_for(transaction_id):
        transaction = (
            db.query(models.Transaction)
            .filter(models.Transaction.transaction_id == transaction_id)
            .with_for_update()
            .first()
        )

        if not transaction:
            _audit(db, user.id, "REJECTED", "Transaction not found",
                   transaction_id=transaction_id)
            db.commit()
            raise RefundError(404, "TRANSACTION_NOT_FOUND", "Transaction not found")

        # ---- Merchant-scope authorization ----
        if not user.can_access_merchant(transaction.merchant_id):
            _audit(db, user.id, "REJECTED",
                   f"Out-of-scope merchant {transaction.merchant_id}",
                   transaction_id=transaction_id)
            db.commit()
            raise RefundError(403, "MERCHANT_OUT_OF_SCOPE",
                              "Transaction is outside your allowed merchant scope")

        already = total_refunded(db, transaction_id)

        # ---- Eligibility (status + currency + fully refunded) ----
        eligible, block_reason = eligibility(transaction, already)
        if not eligible:
            _audit(db, user.id, "REJECTED", block_reason, transaction_id=transaction_id)
            db.commit()
            raise RefundError(422, "NOT_ELIGIBLE", block_reason)

        # ---- Amount rules (amount>0 enforced by schema; check ceilings here) ----
        if amount > transaction.amount:
            _audit(db, user.id, "REJECTED",
                   f"Amount {amount} exceeds transaction amount {transaction.amount}",
                   transaction_id=transaction_id)
            db.commit()
            raise RefundError(422, "AMOUNT_EXCEEDS_TRANSACTION",
                              "Refund amount cannot exceed the original transaction amount")

        remaining = transaction.amount - already
        if amount > remaining:
            _audit(db, user.id, "REJECTED",
                   f"Amount {amount} exceeds remaining refundable {remaining}",
                   transaction_id=transaction_id)
            db.commit()
            raise RefundError(422, "OVER_REFUND",
                              f"Total refunds would exceed the original amount. "
                              f"Remaining refundable: {remaining}")

        # ---- Create the refund (PENDING), audit + ledger, all in one tx ----
        refund = models.Refund(
            refund_id=_new_refund_id(),
            transaction_id=transaction_id,
            amount=amount,
            currency=transaction.currency,
            reason=reason,
            status="PENDING",
            created_by=user.id,
        )
        db.add(refund)
        db.flush()  # assign refund_id for ledger/audit references

        db.add(models.LedgerEntry(
            transaction_id=transaction_id,
            refund_id=refund.refund_id,
            entry_type="REFUND_REVERSAL",
            amount=-amount,            # money flowing back out to the customer
            currency=transaction.currency,
        ))

        _audit(db, user.id, "ALLOWED",
               f"Refund {refund.refund_id} for {amount} {transaction.currency}",
               transaction_id=transaction_id, refund_id=refund.refund_id)

        response_body = {
            "refund_id": refund.refund_id,
            "transaction_id": transaction_id,
            "amount": amount,
            "currency": transaction.currency,
            "status": refund.status,
            "created_at": refund.created_at.isoformat() if refund.created_at else None,
        }

        # ---- Persist idempotency record (unique constraint guards races) ----
        if idempotency_key:
            db.add(models.IdempotencyKey(
                key=idempotency_key,
                transaction_id=transaction_id,
                request_hash=request_hash,
                response_json=response_body,
                status_code=201,
            ))

        try:
            db.commit()
        except IntegrityError:
            # A concurrent identical request inserted the key first.
            db.rollback()
            existing = db.get(models.IdempotencyKey, idempotency_key)
            if existing and existing.request_hash == request_hash:
                return existing.response_json, existing.status_code
            raise RefundError(409, "IDEMPOTENCY_CONFLICT",
                              "Idempotency-Key already used with a different payload")

        # created_at may be set by DB default after commit; refresh for ISO string
        db.refresh(refund)
        response_body["created_at"] = refund.created_at.isoformat()
        return response_body, 201
