---
name: anti-overengineering-review
description: Run this against any plan or diff to catch unnecessary complexity before it lands. Checks that the change solves only the requested problem, adds no needless dependencies/services/abstractions, touches no unrelated files, has a simpler alternative considered, has tests proportional to risk, and is safe for fintech production.
---

# Anti-Overengineering Review

Run this on a proposed plan or a generated diff before accepting it. Answer every
question explicitly. Any "no" or "unsure" blocks acceptance until resolved.

## 1. Scope
- Does the change solve **only** the requested problem?
- Is there scope creep (refactors, renames, "while I'm here" edits)?

## 2. Dependencies
- Were any new packages added? Are they truly necessary, or does the stdlib /
  existing deps already cover it?

## 3. Services & abstractions
- Were new services, queues, caches, brokers, base classes, or generic
  "frameworks" introduced for a problem that didn't need them?
- Could a plain function replace the new abstraction?

## 4. Blast radius
- Were unrelated files changed? Risky files (`auth.py`, `refund_service.py`,
  models, migrations) touched without need?

## 5. Simpler approach
- Is there a smaller, more direct implementation? Describe it. If it exists and
  is safe, prefer it.

## 6. Tests proportional to risk
- Heavy tests on money/authorization invariants, light tests on cosmetic code.
- No giant test suites for trivial changes; no missing tests for money paths.

## 7. Fintech production safety
- Money still integer-typed, no floats.
- Idempotency, over-refund, audit, ledger, and scope checks intact.
- No secrets/PII introduced. Errors fail closed (deny on doubt).

## Verdict
State: ACCEPT / SIMPLIFY / REJECT, with the one or two changes needed to get to
ACCEPT.
