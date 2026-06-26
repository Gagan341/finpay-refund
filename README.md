# FinPay — Admin Refund Module

A runnable full-stack implementation of the FinPay Admin Refund assessment.
**Backend:** Python / FastAPI / SQLAlchemy / SQLite. **Frontend:** React + Vite.

---

## Quick start

You need Python 3.11+ and Node 18+.

### 1. Backend (terminal 1)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
The database (`finpay.db`) and demo data are created automatically on first run.
API docs: http://localhost:8000/docs

### 2. Frontend (terminal 2)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

### 3. Run the tests
```bash
cd backend
pytest -q          # 17 passed
```

---

## Demo logins (top-right switcher in the UI)

| Identity | Token | Refund permission | Merchant scope |
|----------|-------|-------------------|----------------|
| Asha Admin | `token-admin-1` | yes | MER-900, MER-901 |
| Sam Support | `token-support-1` | yes | MER-900 only |
| Vik Viewer | `token-viewer-1` | no | (read-only) |

Try: refund `TXN-10001` (₹5,000) in two ₹2,000 parts, then attempt a third —
it is rejected for over-refund. Switch to Viewer to see the disabled button.

---

## The refund API
```
POST /api/admin/transactions/{transactionId}/refunds
Authorization: Bearer <token>
Idempotency-Key: <uuid>            # optional but recommended
{ "amount": 1000, "reason": "Customer requested partial refund" }
```
Enforces: auth → `refund:create` permission → merchant scope → eligibility
(SUCCESS + INR) → amount bounds → over-refund check (under a per-transaction
lock) → audit + ledger, with idempotency replay/conflict handling.

---

## Where each deliverable lives

| Task | Deliverable | Location |
|------|-------------|----------|
| 1 | AI development workflow | `docs/AI_WORKFLOW.md`, `CLAUDE.md`, `AGENTS.md`, `.cursor/rules/fintech-development.mdc`, `.cursorignore` |
| 2 | Backend implementation | `backend/app/` (service: `services/refund_service.py`) |
| 3 | Frontend implementation | `frontend/src/` |
| 4 | Idempotency & concurrency | `docs/IDEMPOTENCY_CONCURRENCY.md` |
| 5 | AI prompt log | `docs/AI_PROMPT_LOG.md` |
| 6 | Reusable AI skills | `.agents/skills/safe-fintech-change/SKILL.md`, `.agents/skills/anti-overengineering-review/SKILL.md` |
| 7 | Review of flawed code | `docs/CODE_REVIEW.md` |
| 8 | Tests / test plan | `backend/tests/test_refunds.py`, `docs/TEST_PLAN.md` |
| — | Final summary | `docs/FINAL_SUMMARY.md` |

## Notes on production
This is an assessment build. The demo uses SQLite and token auth; the code is
written so the same logic runs on PostgreSQL (`SELECT ... FOR UPDATE`) with real
auth. Money is integer rupees here to match the assessment payloads — production
should use minor units / Decimal. See `docs/FINAL_SUMMARY.md`.
