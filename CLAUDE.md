# CLAUDE.md — Agent guardrails for the FinPay refund codebase

This is fintech code that moves money. Correctness and safety beat speed.

## Stack
- Backend: Python 3.11+, FastAPI, SQLAlchemy, SQLite (demo) / PostgreSQL (prod).
- Frontend: React 18 + Vite, plain CSS.
- Tests: pytest.

## Non-negotiable rules
1. **The backend is authoritative.** Frontend validation is UX only; never rely
   on it for security or money correctness.
2. **Money is integer rupees** in this codebase (matches the assessment payloads).
   Never use floats for money. In real prod, store minor units (paise) or Decimal.
3. **Do not guess business rules.** The contract is the rules table in
   `PART 1 — Candidate Assessment`. If a rule is unclear, stop and ask.
4. **Smallest safe change.** No new dependencies, services, queues, or caches
   without an explicit, justified need.
5. **Every refund attempt is audited.** Both ALLOWED and REJECTED outcomes.
6. **PII is masked at the API boundary.** Never return raw customer identifiers.

## Risky files — review diff carefully, never edit blindly
- `app/auth.py` (authn/authz)
- `app/services/refund_service.py` (all money + idempotency + concurrency logic)
- `app/models.py` (schema)
- anything under migrations, `.env*`, `*.db`

## Before editing a financial flow
Use the `safe-fintech-change` skill: inspect files, summarize current behaviour,
propose the smallest change, list risks, list tests, state assumptions.

## Before accepting a diff
Use the `anti-overengineering-review` skill, then run `cd backend && pytest -q`.

## Secrets / data
No real secrets, tokens, credentials, or customer PII in the repo or in prompts.
Use synthetic data only.
