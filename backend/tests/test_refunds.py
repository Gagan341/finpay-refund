"""
Backend test suite — covers the assessment's test matrix.

Run from backend/:  pytest -q
Uses an isolated in-memory-ish SQLite file so it never touches dev data.
"""
import os
import threading
import pytest

os.environ["DATABASE_URL"] = "sqlite:///./test_finpay.db"

from fastapi.testclient import TestClient
from app.database import Base, engine, SessionLocal
from app import seed
from app.main import app

ADMIN = {"Authorization": "Bearer token-admin-1"}
SUPPORT = {"Authorization": "Bearer token-support-1"}
VIEWER = {"Authorization": "Bearer token-viewer-1"}


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed.seed_if_empty(db)
    finally:
        db.close()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def refund(client, txn, amount, reason="test", headers=ADMIN, key=None):
    h = dict(headers)
    if key:
        h["Idempotency-Key"] = key
    return client.post(f"/api/admin/transactions/{txn}/refunds",
                       json={"amount": amount, "reason": reason}, headers=h)


# ---------------- Authentication ----------------
def test_unauthenticated_cannot_refund(client):
    r = client.post("/api/admin/transactions/TXN-10001/refunds",
                    json={"amount": 100, "reason": "x"})
    assert r.status_code == 401


def test_invalid_token_rejected(client):
    r = refund(client, "TXN-10001", 100, headers={"Authorization": "Bearer nope"})
    assert r.status_code == 401


# ---------------- Authorization ----------------
def test_user_without_permission_cannot_refund(client):
    r = refund(client, "TXN-10001", 100, headers=VIEWER)
    assert r.status_code == 403


# ---------------- Merchant scope ----------------
def test_admin_cannot_refund_out_of_scope_merchant(client):
    # SUPPORT-1 may only touch MER-900; TXN-10006 is MER-901.
    r = refund(client, "TXN-10006", 100, headers=SUPPORT)
    assert r.status_code == 403
    assert r.json()["code"] == "MERCHANT_OUT_OF_SCOPE"


# ---------------- Status ----------------
def test_failed_transaction_cannot_be_refunded(client):
    r = refund(client, "TXN-10004", 100)
    assert r.status_code == 422
    assert r.json()["code"] == "NOT_ELIGIBLE"


def test_unsupported_currency_rejected(client):
    r = refund(client, "TXN-10005", 100, headers=ADMIN)
    assert r.status_code == 422


# ---------------- Amount ----------------
def test_zero_refund_rejected(client):
    r = refund(client, "TXN-10001", 0)
    assert r.status_code == 422  # pydantic validation


def test_negative_refund_rejected(client):
    r = refund(client, "TXN-10001", -50)
    assert r.status_code == 422


def test_refund_greater_than_amount_rejected(client):
    r = refund(client, "TXN-10001", 6000)
    assert r.status_code == 422
    assert r.json()["code"] == "AMOUNT_EXCEEDS_TRANSACTION"


# ---------------- Partial + over-refund ----------------
def test_multiple_partial_refunds_allowed(client):
    assert refund(client, "TXN-10001", 1000).status_code == 201
    assert refund(client, "TXN-10001", 2000).status_code == 201
    detail = client.get("/api/admin/transactions/TXN-10001", headers=ADMIN).json()
    assert detail["total_refunded"] == 3000
    assert detail["remaining_refundable"] == 2000


def test_over_refund_blocked(client):
    assert refund(client, "TXN-10001", 4000).status_code == 201
    r = refund(client, "TXN-10001", 2000)  # 4000+2000 > 5000
    assert r.status_code == 422
    assert r.json()["code"] == "OVER_REFUND"


# ---------------- Idempotency ----------------
def test_same_key_same_payload_returns_same_response(client):
    r1 = refund(client, "TXN-10001", 1000, key="k-1")
    r2 = refund(client, "TXN-10001", 1000, key="k-1")
    assert r1.status_code == 201
    assert r2.json()["refund_id"] == r1.json()["refund_id"]
    # Only ONE refund should exist.
    detail = client.get("/api/admin/transactions/TXN-10001", headers=ADMIN).json()
    assert detail["total_refunded"] == 1000


def test_same_key_different_payload_conflict(client):
    refund(client, "TXN-10001", 1000, key="k-2")
    r = refund(client, "TXN-10001", 2000, key="k-2")
    assert r.status_code == 409
    assert r.json()["code"] == "IDEMPOTENCY_CONFLICT"


# ---------------- Concurrency ----------------
def test_concurrent_refunds_cannot_over_refund(client):
    # Two ₹3000 refunds on a ₹5000 txn: only one may succeed.
    results = {}

    def do(i):
        results[i] = refund(client, "TXN-10001", 3000, reason=f"c{i}").status_code

    threads = [threading.Thread(target=do, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    codes = sorted(results.values())
    assert codes == [201, 422], f"expected one success one reject, got {codes}"
    detail = client.get("/api/admin/transactions/TXN-10001", headers=ADMIN).json()
    assert detail["total_refunded"] == 3000


# ---------------- Audit + ledger ----------------
def test_refund_creates_audit_and_ledger(client):
    refund(client, "TXN-10001", 1000)
    from app import models
    db = SessionLocal()
    try:
        audits = db.query(models.AuditLog).filter_by(transaction_id="TXN-10001").all()
        ledgers = db.query(models.LedgerEntry).filter_by(transaction_id="TXN-10001").all()
        assert any(a.outcome == "ALLOWED" for a in audits)
        assert len(ledgers) == 1
        assert ledgers[0].amount == -1000  # money out
    finally:
        db.close()


def test_rejected_attempt_also_audited(client):
    refund(client, "TXN-10001", 99999)  # exceeds amount
    from app import models
    db = SessionLocal()
    try:
        audits = db.query(models.AuditLog).filter_by(transaction_id="TXN-10001").all()
        assert any(a.outcome == "REJECTED" for a in audits)
    finally:
        db.close()


# ---------------- PII masking ----------------
def test_user_id_is_masked_in_api(client):
    detail = client.get("/api/admin/transactions/TXN-10001", headers=ADMIN).json()
    assert detail["user_id"].endswith("-501")
    assert detail["user_id"].startswith("*")
    assert "USER" not in detail["user_id"]
