# AI Prompt Log (Task 5)

## Tool used
Claude (Claude Code style workflow) — used to scaffold the FastAPI service, the
React UI, and the tests, with manual review and verification at each step.

---

## Prompt 1 — Scaffold the refund service
> "Implement `create_refund` for the FinPay rules: SUCCESS+INR only, amount>0,
> amount ≤ original, multiple partial refunds, total ≤ original, idempotency
> key (same payload→original response, different→409), merchant scope, audit on
> every attempt, ledger reversal on success. FastAPI + SQLAlchemy."

### AI output accepted
The overall structure: a single `refund_service` module, a `RefundError` with
status/code/message, the rule ordering (auth → permission → scope → eligibility
→ amount → over-refund), and the audit/ledger writes.

### AI output rejected
- The first draft used `float` for amounts and `count(*)`-based refund IDs.
- It computed `total_refunded` **outside** the lock and only counted `SUCCESS`
  refunds (ignoring `PENDING`).

### Why rejected
Floats are unsafe for money. Counting only SUCCESS lets two PENDING refunds
over-refund. Computing the total outside the lock reintroduces the race the
lock exists to prevent.

### Manual verification
Switched amounts to integer rupees, counted PENDING+SUCCESS, moved the total
recompute inside the per-transaction lock, replaced the ID scheme with a random
token. Added `test_concurrent_refunds_cannot_over_refund` and confirmed exactly
one 201 / one 422.

### Final assumptions
Amounts are whole rupees; PENDING refunds reserve balance.

---

## Prompt 2 — Concurrency on SQLite
> "How do I make `with_for_update` safe on SQLite for the concurrent-refund test?"

### AI output accepted
The recommendation to keep `with_for_update()` (real lock on Postgres) and add a
per-transaction application lock plus WAL + busy_timeout for the SQLite demo.

### AI output rejected
A suggestion to add Redis-based distributed locking.

### Why rejected
Overengineering — Redis is an unnecessary dependency for a single-process demo,
and the assessment explicitly penalizes needless services. The app lock plus
Postgres row lock in prod is sufficient.

### Manual verification
Ran the threaded concurrency test repeatedly; always one success, one rejection,
total never exceeds the original.

### Final assumptions
Demo runs single-process; production uses Postgres row locks (documented).

---

## Prompt 3 — React refund modal
> "Build a refund modal with amount/reason, remaining balance, loading/error/
> success, permission-disabled state, double-submit prevention."

### AI output accepted
Component structure, the disabled-button-while-submitting pattern, and the
remaining-balance display.

### AI output rejected
- AI added client-side "authoritative" validation language and a second
  client-generated refund id.
- It initially generated a **new** idempotency key on each retry click.

### Why rejected
Client validation must be UX-only; the backend is authoritative. A new key per
retry defeats idempotency. Fixed by generating one key per modal session and
reusing it.

### Manual verification
Built the app (`npm run build`), exercised the flow against the running API,
double-clicked confirm and verified only one refund is created.

### Final assumptions
One idempotency key per refund attempt, reused on retry.

---

## Prompt 4 — Review the flawed Task 7 snippet
> "Review this refund route for production-readiness."

### AI output accepted
Most of the defect list (auth, scope, over-refund, idempotency, atomicity).

### AI output rejected
AI initially said it could be "approved with minor fixes".

### Why rejected
The defects are loss-bearing (missing authz + over-refund + premature SUCCESS).
The honest verdict is **do not approve**; it needs a rewrite.

### Manual verification
Cross-checked each defect against the implemented service to confirm the
rewrite actually closes it.

### Final assumptions
None.

---

## Final assumptions (overall)
- Money is integer rupees (matches the assessment payloads); prod would use
  minor units / Decimal.
- Refunds are created `PENDING`; PSP settlement (PENDING→SUCCESS) is out of scope.
- Bearer tokens map to seeded users for the demo; prod uses JWT/OAuth.
- Demo DB is SQLite; prod is PostgreSQL with `SELECT ... FOR UPDATE`.
