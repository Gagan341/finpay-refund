# AI_WORKFLOW.md

How AI tools (Claude Code / Cursor / Copilot / Codex) are used **safely** on the
FinPay refund codebase. The rule of thumb: **AI accelerates typing, it never owns
business correctness.** Every financial rule is enforced and tested by a human-
reviewed backend.

## 1. How I give project context to AI

- A root `CLAUDE.md` / `AGENTS.md` pins the stack, the money model (integer
  rupees, never floats), the authoritative-backend rule, and the list of risky
  files.
- A Cursor rule (`.cursor/rules/fintech-development.mdc`) auto-attaches the same
  guardrails to every edit in this repo.
- Before any refund-flow change I point AI at the **source of truth**: the
  business-rules table in `PART 1 — Candidate Assessment`, `app/services/refund_service.py`,
  and the test matrix in `tests/test_refunds.py`.

## 2. How I stop AI from guessing business rules

- The rules table is treated as a contract. The `safe-fintech-change` skill
  forces AI to *quote the rule it is implementing* and stop and ask if a rule is
  ambiguous instead of inventing one.
- Refund eligibility, currency support, over-refund limits, and idempotency
  semantics are written once in `refund_service.py` and covered by named tests.
  AI is not allowed to "improve" these without a failing test that justifies it.
- If AI cannot cite where a behaviour comes from (rules table, test, or existing
  code), that behaviour is rejected.

## 3. How I stop AI from overengineering

- The `anti-overengineering-review` skill runs against every plan/diff: no new
  queues, caches, message brokers, microservices, or dependencies unless the
  task genuinely requires them.
- Default to the **smallest safe change**. The whole refund engine is one
  service module with no external infrastructure — SQLite + in-process locking
  is enough for the assessment and maps cleanly to Postgres in prod.
- Tests must be **proportional to risk**: heavy coverage on money/authorization
  invariants, light coverage on formatting.

## 4. How I prevent AI from touching risky files

- `.cursorignore` keeps AI out of secrets, env files, lockfiles, migrations,
  and the local database.
- The risky-files list in `CLAUDE.md` (auth, refund service, ledger, migrations)
  requires an explicit "I am about to edit a risky file" acknowledgement plus a
  diff review before changes are accepted.

## 5. How I handle secrets, PII, payment data, tokens, production config

- No real secrets in the repo. `DATABASE_URL` and tokens come from env; the demo
  uses obvious fake tokens (`token-admin-1`).
- PII is masked at the API boundary (`schemas.mask_id`) so customer identifiers
  never leave the backend in the clear.
- AI is never pasted real payment data, production credentials, or customer PII.
  Prompts use synthetic data only.
- `.env`, `*.db`, and key material are git-ignored and cursor-ignored.

## 6. How I verify AI-generated code

1. Read the diff line by line — no blind "accept all".
2. Run `pytest` (the test matrix covers auth, scope, amounts, over-refund,
   idempotency, concurrency, audit, ledger, masking).
3. Manually exercise the flow against the running API (curl) and the UI.
4. For any money/authorization change, confirm a test exists that would fail if
   the rule were removed.

## 7. Reusable commands / rules / skills

- `safe-fintech-change` skill — pre-flight checklist before editing financial flows.
- `anti-overengineering-review` skill — complexity gate on plans and diffs.
- `.cursor/rules/fintech-development.mdc` — always-on repo guardrails.
- Standard verify command: `cd backend && pytest -q` before accepting any change.
