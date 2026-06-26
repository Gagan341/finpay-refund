# Final Summary

## What I built
A runnable FinPay Admin Refund Module: a FastAPI + SQLAlchemy (SQLite) backend
that enforces every refund business rule, and a React + Vite admin UI with a
transaction list, detail view, a refundable-balance gauge, a refund modal, and a
refund history ledger. The refund endpoint handles authentication,
authorization, merchant scope, eligibility, partial refunds, over-refund
prevention, idempotency (replay + conflict), per-transaction concurrency
control, audit logging, ledger reversal entries, and PII masking. A pytest suite
(17 tests) covers the full assessment matrix and passes.

## AI tools used
Claude, in a Claude Code–style workflow — scaffolding code and tests, with
human review and verification at each step.

## What AI helped with
Scaffolding the service structure, the React components, the test skeletons, and
draft documentation. It accelerated typing; it did not own correctness.

## What AI got wrong or missed
- Used floats for money and counted only SUCCESS refunds (would allow
  over-refund via PENDING).
- Computed the refund total outside the concurrency lock.
- Suggested Redis locking (overengineering) for a single-process demo.
- Generated a fresh idempotency key on each retry (defeats idempotency).
- Initially soft-graded the flawed Task 7 snippet as "approve with minor fixes".

## What I rejected from AI output
Float money, unsafe ID generation, out-of-lock total calculation, the Redis
dependency, per-retry idempotency keys, and client-side "authoritative"
validation. See `docs/AI_PROMPT_LOG.md` for specifics.

## Assumptions made
- Amounts are whole rupees (matches the assessment payloads); prod would use
  minor units / Decimal.
- Refunds start `PENDING`; PSP settlement is out of scope.
- Bearer tokens map to seeded users for the demo; prod uses JWT/OAuth.
- Demo uses SQLite; prod uses PostgreSQL with `SELECT ... FOR UPDATE`.

## Tests added or planned
17 automated backend tests (auth, permission, scope, status, currency, amount
bounds, partial, over-refund, idempotency replay + conflict, concurrency, audit
for allowed and rejected, ledger, PII masking). Frontend behaviours covered by
component logic + a manual checklist; a React Testing Library suite is the next
step. See `docs/TEST_PLAN.md`.

## Risks remaining
- The SQLite demo relies on an app-level lock; production correctness depends on
  switching to Postgres row locks (documented).
- No real PSP integration; PENDING→SUCCESS reconciliation is stubbed.
- Demo auth is token-based, not a real identity provider.
- Idempotency keys have no TTL/cleanup in the demo.

## What I would improve with more time
- Move to Postgres + Alembic migrations; drop the app lock in favour of
  `SELECT ... FOR UPDATE` and add a DB-level invariant as defense-in-depth.
- Real PSP call outside the DB transaction with webhook-driven status updates.
- React Testing Library + Playwright coverage for the UI flows.
- Rate limiting, structured logging, and idempotency-key TTL.

## Would I approve this for production?
**Conditional.**

Reason: The business logic, authorization, idempotency, concurrency safety,
auditing, and tests are production-grade in design and pass. Before a real
production deploy it must (1) run on PostgreSQL with row locks instead of the
SQLite app lock, (2) integrate a real payment provider with async settlement,
and (3) replace demo token auth with the real identity provider. With those
three changes it would be approvable.
