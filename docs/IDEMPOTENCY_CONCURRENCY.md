# Idempotency & Concurrency Design (Task 4)

This explains how the system prevents **duplicate** and **excessive** refunds.
Implementation lives in `backend/app/services/refund_service.py`.

## The two scenarios

### A. Timed-out retry must not create two refunds
Customer paid ₹5,000; support initiates a ₹5,000 refund; the UI times out and
retries the same request.

**Solution — idempotency keys.** The client generates one `Idempotency-Key` per
refund attempt (in `RefundModal`, via `crypto.randomUUID()`), and **reuses the
same key on retry**. On the server:

- We store the key with a SHA-256 hash of the normalized payload
  (`transaction_id` + `amount` + `reason`) and the original response.
- **Same key + same payload** → we return the *original* stored response. No
  second refund is created.
- The idempotency table has a `UNIQUE` constraint on the key, so even two
  retries racing in parallel cannot both insert — the loser catches the
  `IntegrityError` and returns the stored response.

### B. Two concurrent refunds must not over-refund
Two admins each submit ₹3,000 on a transaction with ₹5,000 remaining.

**Solution — serialize per transaction + recompute under lock.**

- All refund work for a given `transaction_id` runs inside a per-transaction
  lock, and the transaction row is read with `with_for_update()`.
- The total already refunded is **recomputed inside the lock**, then the new
  amount is checked against the remaining balance.
- So the sequence is: admin 1 acquires the lock, sees ₹0 refunded, books ₹3,000,
  releases. Admin 2 then acquires the lock, recomputes ₹3,000 refunded
  (remaining ₹2,000), and is rejected with `422 OVER_REFUND`. Result: one
  success, one rejection, total never exceeds ₹5,000.

This is verified by `test_concurrent_refunds_cannot_over_refund`, which fires two
₹3,000 requests from threads and asserts exactly one `201` and one `422`.

## Point-by-point

1. **Idempotency key storage.** Table `idempotency_keys(key PK, transaction_id,
   request_hash, response_json, status_code, created_at)`. Key is globally
   unique.

2. **Same key + same payload.** Hashes match → return the stored
   `response_json` and `status_code` verbatim. Idempotent, no new side effects.

3. **Same key + different payload.** Hashes differ → `409 IDEMPOTENCY_CONFLICT`.
   We never silently apply a different operation under a reused key.

4. **Database transaction.** Refund creation, the ledger reversal entry, the
   audit row, and the idempotency record are committed together. If any fails,
   the whole unit rolls back — no partial refunds.

5. **Row locking / concurrency control.** `with_for_update()` is a real row lock
   on Postgres/MySQL. SQLite (used for the runnable demo) does not support
   `SELECT ... FOR UPDATE`, so we additionally:
   - hold a per-`transaction_id` application lock, and
   - run SQLite in WAL mode with a busy timeout so writers serialize.
   **In production on Postgres the row lock alone is authoritative** and the
   application lock can be dropped; it exists only to make the SQLite demo
   correct.

6. **Refund total calculation.** `total_refunded()` sums refunds in `PENDING` or
   `SUCCESS` status (a pending refund still reserves the balance) and is always
   evaluated inside the lock before booking a new refund.

7. **Audit trail.** Every attempt writes an `audit_logs` row with outcome
   `ALLOWED`, `REJECTED`, `DUPLICATE`, or `CONFLICT` — including the rejections,
   so over-refund and conflict attempts are traceable.

## Production hardening (beyond the demo)
- Use Postgres; rely on `SELECT ... FOR UPDATE` and drop the app lock.
- Add a DB `CHECK`/trigger or a `transaction_refund_totals` row with a
  constraint as defense-in-depth against the invariant.
- Give idempotency keys a TTL and scope them per (user, endpoint).
- Move the external PSP call out of the DB transaction; reconcile PENDING→SUCCESS
  asynchronously via the payment provider webhook.
