---
name: safe-fintech-change
description: Run this BEFORE writing any code that touches payment, refund, wallet, ledger, merchant, admin, or financial-data flows. Forces inspection, a behaviour summary, the smallest safe change, risk and test enumeration, and explicit assumptions — and forbids guessing business rules.
---

# Safe Fintech Change

Use this checklist before editing any financial flow. Do **not** start writing
code until every step is complete. If you cannot complete a step, stop and ask
the human.

## 1. Inspect relevant files first
List the files you will read and read them before proposing changes:
- The business-rules source of truth (assessment rules table / spec).
- `app/services/refund_service.py` and any model it touches.
- `app/auth.py` for authorization implications.
- Existing tests in `tests/` that cover the area.

## 2. Summarize current behaviour
In 3–6 bullet points, describe what the code does **today** for this flow,
including which rule each branch enforces. If you cannot explain it, you are not
ready to change it.

## 3. Propose the smallest safe change
State the minimal diff that satisfies the requirement. Prefer editing one
function over adding a layer. Call out anything you are deliberately *not*
changing.

## 4. Identify risks
List concrete risks: over-refund, double refund, missing audit, broken scope
check, money type bugs (floats), idempotency regressions, lock scope errors,
PII leakage.

## 5. List tests
Name the tests that must pass and any new tests required. For money or auth
changes there MUST be a test that fails if the rule is removed.

## 6. State assumptions
Write down every assumption (e.g. currency, rounding, who can refund). Surface
them to the human rather than baking silent guesses into code.

## 7. Never guess business logic
If a rule is ambiguous or unstated, STOP and ask. Do not infer financial
behaviour from naming, similar code, or "what seems reasonable".

Only after all seven steps may you write code.
