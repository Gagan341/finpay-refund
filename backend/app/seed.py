"""
Seed demo data. Tokens are printed in the README so you can log in from the UI.

Users illustrate every authorization path:
  - ADMIN-1   : refund permission, merchants [MER-900, MER-901]
  - SUPPORT-1 : refund permission, merchant  [MER-900] only
  - VIEWER-1  : NO refund permission (read-only)
"""
import datetime as dt
from sqlalchemy.orm import Session
from . import models


def seed_if_empty(db: Session):
    if db.query(models.User).count() > 0:
        return

    users = [
        models.User(
            id="ADMIN-1", name="Asha Admin", role="admin",
            permissions=["refund:create"],
            allowed_merchant_ids=["MER-900", "MER-901"],
            api_token="token-admin-1",
        ),
        models.User(
            id="SUPPORT-1", name="Sam Support", role="support",
            permissions=["refund:create"],
            allowed_merchant_ids=["MER-900"],
            api_token="token-support-1",
        ),
        models.User(
            id="VIEWER-1", name="Vik Viewer", role="viewer",
            permissions=[],
            allowed_merchant_ids=["MER-900", "MER-901"],
            api_token="token-viewer-1",
        ),
    ]
    db.add_all(users)

    base = dt.datetime(2026, 6, 10, 10, 30, tzinfo=dt.timezone.utc)
    txns = [
        models.Transaction(
            transaction_id="TXN-10001", user_id="USER-501", merchant_id="MER-900",
            amount=5000, currency="INR", status="SUCCESS",
            payment_method="UPI", created_at=base,
        ),
        models.Transaction(
            transaction_id="TXN-10002", user_id="USER-502", merchant_id="MER-900",
            amount=2000, currency="INR", status="SUCCESS",
            payment_method="CARD", created_at=base,
        ),
        models.Transaction(
            transaction_id="TXN-10003", user_id="USER-503", merchant_id="MER-901",
            amount=8000, currency="INR", status="SUCCESS",
            payment_method="NETBANKING", created_at=base,
        ),
        # Not eligible: failed transaction
        models.Transaction(
            transaction_id="TXN-10004", user_id="USER-504", merchant_id="MER-900",
            amount=1500, currency="INR", status="FAILED",
            payment_method="UPI", created_at=base,
        ),
        # Not eligible: unsupported currency
        models.Transaction(
            transaction_id="TXN-10005", user_id="USER-505", merchant_id="MER-901",
            amount=3000, currency="USD", status="SUCCESS",
            payment_method="CARD", created_at=base,
        ),
        # Belongs to a merchant SUPPORT-1 cannot access
        models.Transaction(
            transaction_id="TXN-10006", user_id="USER-506", merchant_id="MER-901",
            amount=4000, currency="INR", status="SUCCESS",
            payment_method="UPI", created_at=base,
        ),
    ]
    db.add_all(txns)
    db.commit()
