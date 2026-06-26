"""
ORM models.

Money handling: amounts are stored as INTEGER rupees to match the assessment's
example payloads (amount: 5000 == ₹5000). Integers avoid floating-point rounding
bugs. In real production we would store *minor units* (paise) as integers or use
NUMERIC/Decimal — never a float for money.
"""
import datetime as dt
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Text, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from .database import Base


def _utcnow():
    return dt.datetime.now(dt.timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)            # e.g. ADMIN-1
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)            # admin | support | viewer
    # Comma-free JSON list of permissions, e.g. ["refund:create"]
    permissions = Column(JSON, nullable=False, default=list)
    # Merchant scope. "*" means all merchants.
    allowed_merchant_ids = Column(JSON, nullable=False, default=list)
    api_token = Column(String, unique=True, nullable=False)

    def has_permission(self, perm: str) -> bool:
        return perm in (self.permissions or [])

    def can_access_merchant(self, merchant_id: str) -> bool:
        scope = self.allowed_merchant_ids or []
        return "*" in scope or merchant_id in scope


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    merchant_id = Column(String, nullable=False, index=True)
    amount = Column(Integer, nullable=False)          # rupees
    currency = Column(String, nullable=False)
    status = Column(String, nullable=False)           # SUCCESS | FAILED | PENDING
    payment_method = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    refunds = relationship("Refund", back_populates="transaction")


class Refund(Base):
    __tablename__ = "refunds"

    refund_id = Column(String, primary_key=True)
    transaction_id = Column(String, ForeignKey("transactions.transaction_id"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)          # rupees
    currency = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    status = Column(String, nullable=False)           # PENDING | SUCCESS | FAILED
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    transaction = relationship("Transaction", back_populates="refunds")


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    __table_args__ = (UniqueConstraint("key", name="uq_idempotency_key"),)

    key = Column(String, primary_key=True)
    transaction_id = Column(String, nullable=False)
    request_hash = Column(String, nullable=False)     # sha256 of normalized body
    response_json = Column(JSON, nullable=True)        # stored original response
    status_code = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_user_id = Column(String, nullable=False)
    action = Column(String, nullable=False)            # REFUND_ATTEMPT
    transaction_id = Column(String, nullable=True)
    refund_id = Column(String, nullable=True)
    outcome = Column(String, nullable=False)           # ALLOWED | REJECTED | DUPLICATE | CONFLICT
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(String, nullable=False, index=True)
    refund_id = Column(String, nullable=True)
    entry_type = Column(String, nullable=False)        # REFUND_REVERSAL
    amount = Column(Integer, nullable=False)           # rupees (negative = money out)
    currency = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow)
