# Task 8 — Testing

Automated tests live in `backend/tests/test_refunds.py` and run with `pytest`.
They use an isolated SQLite file and the seeded users/transactions. All backend
rows in the matrix below are covered by passing automated tests; frontend rows
are covered by component behaviour plus the manual checklist.

Run: `cd backend && pytest -q`  → **17 passed**.

| Area | Test case | Where |
|------|-----------|-------|
| Authentication | Unauthenticated user cannot refund | `test_unauthenticated_cannot_refund` |
| Authentication | Invalid token rejected | `test_invalid_token_rejected` |
| Authorization | User without refund permission cannot refund | `test_user_without_permission_cannot_refund` |
| Merchant scope | Admin for Merchant A cannot refund Merchant B | `test_admin_cannot_refund_out_of_scope_merchant` |
| Status | Failed transaction cannot be refunded | `test_failed_transaction_cannot_be_refunded` |
| Currency | Non-INR transaction rejected | `test_unsupported_currency_rejected` |
| Amount | Zero refund rejected | `test_zero_refund_rejected` |
| Amount | Negative refund rejected | `test_negative_refund_rejected` |
| Amount | Refund greater than transaction amount rejected | `test_refund_greater_than_amount_rejected` |
| Partial refund | Multiple partial refunds allowed | `test_multiple_partial_refunds_allowed` |
| Over-refund | Total refunded cannot exceed original | `test_over_refund_blocked` |
| Idempotency | Same key + same payload → same response | `test_same_key_same_payload_returns_same_response` |
| Idempotency conflict | Same key + different payload → 409 | `test_same_key_different_payload_conflict` |
| Concurrency | Two simultaneous refunds cannot over-refund | `test_concurrent_refunds_cannot_over_refund` |
| Audit | Refund attempt creates audit log (allowed) | `test_refund_creates_audit_and_ledger` |
| Audit | Rejected attempt also audited | `test_rejected_attempt_also_audited` |
| Ledger | Refund creates reversal entry | `test_refund_creates_audit_and_ledger` |
| Data privacy | Customer id masked in API output | `test_user_id_is_masked_in_api` |

## Frontend test plan
These are validated through the component logic and the manual checklist below
(a React Testing Library suite would automate them in a longer engagement):

- **Refund button disabled when not eligible** — `Detail` computes `blocked`
  from permission + eligibility + remaining balance and disables the button,
  showing the reason.
- **Double-submit prevented** — the confirm button is disabled while
  `submitting`, and a single idempotency key per attempt is reused so the
  backend de-duplicates any request that slips through.
- **Error state shown clearly** — API errors render in a red banner in the modal.
- **Sensitive data masked** — the UI only ever receives the masked `user_id`
  from the backend (e.g. `****-501`), so masking cannot be bypassed client-side.
- **Loading / success states** — spinner during submit; success banner with the
  new refund id.

## Manual verification checklist
1. As Viewer: refund button disabled with "no permission" reason.
2. As Support: `TXN-10006` (MER-901) not visible / refund blocked by scope.
3. Refund `TXN-10001` ₹2,000 then ₹2,000 → gauge shows ₹4,000 refunded,
   ₹1,000 remaining; a third ₹2,000 is rejected.
4. Submit twice fast → only one refund appears in history.
5. Customer id always renders masked.
