import React, { useMemo, useRef, useState } from "react";
import { money, newIdempotencyKey } from "../utils";
import { api } from "../api";

/**
 * Refund modal.
 *
 * Frontend validation here is for UX only (instant feedback). The backend
 * re-validates everything and is authoritative. Double-submit is prevented
 * three ways: the submit button is disabled while in-flight, and a single
 * idempotency key is generated per attempt and reused on retry so the backend
 * de-duplicates even if a request slips through.
 */
export default function RefundModal({ token, txn, onClose, onSuccess }) {
  const [amount, setAmount] = useState("");
  const [reason, setReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // One key per modal session; reused if the user retries after a network error.
  const idemKey = useRef(newIdempotencyKey());

  const remaining = txn.remaining_refundable;

  const validationError = useMemo(() => {
    if (amount === "") return null;
    const n = Number(amount);
    if (!Number.isInteger(n)) return "Enter a whole rupee amount.";
    if (n <= 0) return "Amount must be greater than 0.";
    if (n > remaining) return `Amount cannot exceed the remaining ${money(remaining)}.`;
    return null;
  }, [amount, remaining]);

  const canSubmit =
    !submitting &&
    !success &&
    amount !== "" &&
    !validationError &&
    reason.trim().length > 0;

  async function handleSubmit() {
    if (!canSubmit) return;
    setSubmitting(true);
    setError(null);
    try {
      const result = await api.createRefund(
        token,
        txn.transaction_id,
        { amount: Number(amount), reason: reason.trim() },
        idemKey.current
      );
      setSuccess(result);
      onSuccess?.();
    } catch (e) {
      // Keep the same idempotency key so a retry is safe.
      setError(e.message || "Refund failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Initiate refund">
      <div className="modal">
        <h3>Initiate refund</h3>
        <div className="sub mono">{txn.transaction_id} · remaining {money(remaining)}</div>

        {error && <div className="banner error">{error}</div>}
        {success && (
          <div className="banner success">
            Refund {success.refund_id} created — status {success.status}.
          </div>
        )}

        {!success && (
          <>
            <div className="field">
              <label htmlFor="amt">Refund amount (₹)</label>
              <input
                id="amt"
                className="mono"
                type="number"
                min="1"
                max={remaining}
                value={amount}
                disabled={submitting}
                onChange={(e) => setAmount(e.target.value)}
                placeholder={`Up to ${remaining}`}
              />
              {validationError && <div className="field-err">{validationError}</div>}
              <div className="hint">Whole rupees. Partial refunds are allowed.</div>
            </div>

            <div className="field">
              <label htmlFor="reason">Reason</label>
              <textarea
                id="reason"
                rows={3}
                value={reason}
                disabled={submitting}
                onChange={(e) => setReason(e.target.value)}
                placeholder="e.g. Customer requested partial refund"
              />
            </div>
          </>
        )}

        <div className="modal-actions">
          <button className="btn btn-ghost" onClick={onClose} disabled={submitting}>
            {success ? "Done" : "Cancel"}
          </button>
          {!success && (
            <button className="btn btn-primary" onClick={handleSubmit} disabled={!canSubmit}>
              {submitting && <span className="spinner" />}
              {submitting ? "Processing…" : "Confirm refund"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
