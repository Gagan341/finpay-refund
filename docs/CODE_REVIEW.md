# Task 7 — Review of the AI-Generated Code

```js
router.post("/api/admin/transactions/:id/refunds", async (req, res) => {
  const transaction = await Transaction.findByPk(req.params.id);
  if (!transaction) return res.status(404).json({ error: "Transaction not found" });
  const refund = await Refund.create({
    transactionId: transaction.id,
    amount: req.body.amount,
    reason: req.body.reason,
    status: "SUCCESS"
  });
  transaction.status = "REFUNDED";
  await transaction.save();
  return res.json(refund);
});
```

## 1. What is wrong with this code

- **No authentication.** Anyone who can reach the route can issue refunds.
- **No authorization / permission check.** No `refund:create` check.
- **No merchant-scope check.** An admin for Merchant A can refund Merchant B.
- **No eligibility check.** Refunds a FAILED/PENDING transaction or a non-INR one.
- **No amount validation.** Accepts zero, negative, `NaN`, or strings; trusts
  `req.body.amount` directly.
- **No over-refund / partial-refund logic.** No check against the original
  amount or the sum of prior refunds — unlimited refunds possible.
- **No idempotency.** A retried request creates a second refund.
- **No concurrency control.** Two simultaneous requests both succeed and
  over-refund; there is no row lock or recompute-under-lock.
- **Marks `status: "SUCCESS"` immediately.** A real refund is async (PSP
  settlement); it should start `PENDING`, not assume success.
- **Overwrites `transaction.status = "REFUNDED"`** even for a *partial* refund,
  destroying the real status and blocking further legitimate refunds.
- **No audit log, no ledger/reversal entry.**
- **No DB transaction.** The refund insert and the transaction update are not
  atomic — a crash between them leaves inconsistent state.
- **No PII masking** in the response; returns the raw refund/transaction object.
- **Weak error handling.** No try/catch; an exception becomes an unhandled 500.

## 2. Highest-risk issues
1. **Missing authorization + merchant scope** — direct financial-loss and data-
   exposure path; anyone can refund anyone.
2. **No over-refund / idempotency / concurrency control** — duplicate and
   excessive refunds, i.e. real money leaving incorrectly.
3. **Non-atomic writes + premature SUCCESS** — corrupt ledger/transaction state.

These are "money leaves the company incorrectly" bugs, so they are P0.

## 3. What I would fix first
Authorization and the money invariants, together, because they are the
loss-bearing defects:
1. Require auth → `refund:create` permission → merchant scope.
2. Wrap in a DB transaction; lock the transaction row; recompute total refunded;
   reject over-refund.
3. Add idempotency (same key+payload → original response; different → 409).
4. Start refunds `PENDING`; stop blindly setting the transaction to `REFUNDED`.
5. Validate amount (`> 0`, integer, `<= remaining`).
6. Write an audit row for every attempt and a ledger reversal on success.
7. Mask PII and add error handling.

(This is exactly what `app/services/refund_service.py` in this submission does.)

## 4. Tests I would add
- Unauthenticated → 401; no permission → 403; out-of-scope merchant → 403.
- FAILED/non-INR transaction → rejected.
- amount 0 / negative / > transaction amount → rejected.
- multiple partial refunds allowed; total > original → rejected.
- same idempotency key+payload → same response, one refund only.
- same key + different payload → 409.
- two concurrent refunds cannot exceed remaining balance.
- audit row created for allowed and rejected attempts.
- ledger reversal created on success.
- response masks customer PII.

## 5. Would I approve this for production?
**No.** It is missing authentication, authorization, scope, validation,
over-refund protection, idempotency, concurrency control, atomicity, audit,
and ledger handling, and it mislabels refunds as immediately successful while
corrupting the transaction status. For code that moves money this is unsafe and
must be rewritten (as done in this submission) before it could be approved.
