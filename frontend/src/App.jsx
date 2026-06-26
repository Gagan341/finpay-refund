import React, { useEffect, useState, useCallback } from "react";
import { api } from "./api";
import { money, dateTime } from "./utils";
import RefundModal from "./components/RefundModal";

// Demo identities map to seeded backend tokens. In production the token would
// come from an auth flow, never a dropdown.
const IDENTITIES = [
  { token: "token-admin-1", label: "Asha Admin (refund · MER-900, MER-901)" },
  { token: "token-support-1", label: "Sam Support (refund · MER-900 only)" },
  { token: "token-viewer-1", label: "Vik Viewer (no refund permission)" },
];

export default function App() {
  const [token, setToken] = useState(IDENTITIES[0].token);
  const [me, setMe] = useState(null);
  const [txns, setTxns] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [loadErr, setLoadErr] = useState(null);

  const loadList = useCallback(async () => {
    setLoadErr(null);
    try {
      const [meRes, list] = await Promise.all([api.me(token), api.listTransactions(token)]);
      setMe(meRes);
      setTxns(list);
      // Keep selection if still visible, else pick first.
      if (!list.find((t) => t.transaction_id === selectedId)) {
        setSelectedId(list[0]?.transaction_id ?? null);
      }
    } catch (e) {
      setLoadErr(e.message);
      setMe(null);
      setTxns([]);
    }
  }, [token, selectedId]);

  const loadDetail = useCallback(async () => {
    if (!selectedId) {
      setDetail(null);
      return;
    }
    try {
      setDetail(await api.getTransaction(token, selectedId));
    } catch (e) {
      setDetail(null);
      setLoadErr(e.message);
    }
  }, [token, selectedId]);

  useEffect(() => { loadList(); }, [token]); // eslint-disable-line
  useEffect(() => { loadDetail(); }, [selectedId, token]); // eslint-disable-line

  async function refreshAll() {
    await loadDetail();
    await loadList();
  }

  return (
    <>
      <header className="topbar">
        <div className="brand">
          <span className="logo">Fin<span className="pay">Pay</span></span>
          <span className="tag">Refund Console</span>
        </div>
        <div className="identity">
          {me && <span className="role-pill">{me.role}</span>}
          <span>Acting as</span>
          <select value={token} onChange={(e) => setToken(e.target.value)} aria-label="Switch identity">
            {IDENTITIES.map((i) => (
              <option key={i.token} value={i.token}>{i.label}</option>
            ))}
          </select>
        </div>
      </header>

      <div className="shell">
        <aside className="sidebar">
          <h2>Transactions in scope</h2>
          {loadErr && <div className="banner error">{loadErr}</div>}
          {txns.length === 0 && !loadErr && <div className="empty">No transactions visible.</div>}
          {txns.map((t) => (
            <button
              key={t.transaction_id}
              className={`txn-item ${t.transaction_id === selectedId ? "active" : ""}`}
              onClick={() => setSelectedId(t.transaction_id)}
            >
              <div className="row1">
                <span className="id mono">{t.transaction_id}</span>
                <span className="amt mono">{money(t.amount)}</span>
              </div>
              <div className="row2">
                <span className="meta mono">{t.merchant_id} · {t.payment_method}</span>
                <span className={`chip ${t.status}`}>{t.status}</span>
              </div>
            </button>
          ))}
        </aside>

        <main className="workspace">
          {!detail && <div className="placeholder">Select a transaction to view details.</div>}
          {detail && (
            <Detail
              detail={detail}
              canRefund={me?.can_refund}
              onRefundClick={() => setShowModal(true)}
            />
          )}
        </main>
      </div>

      {showModal && detail && (
        <RefundModal
          token={token}
          txn={detail}
          onClose={() => setShowModal(false)}
          onSuccess={refreshAll}
        />
      )}
    </>
  );
}

function Detail({ detail, canRefund, onRefundClick }) {
  const {
    transaction_id, user_id, merchant_id, amount, currency, status,
    payment_method, created_at, total_refunded, remaining_refundable,
    refund_eligible, refund_block_reason, refunds,
  } = detail;

  const refundedPct = amount ? (total_refunded / amount) * 100 : 0;
  const remainingPct = 100 - refundedPct;

  // Permission gate first, then eligibility. Backend enforces both regardless.
  const blocked = !canRefund || !refund_eligible || remaining_refundable <= 0;
  let blockReason = null;
  if (!canRefund) blockReason = "Your role does not have refund permission.";
  else if (!refund_eligible) blockReason = refund_block_reason;
  else if (remaining_refundable <= 0) blockReason = "Nothing left to refund.";

  return (
    <>
      <section className="panel">
        <div className="detail-head">
          <div>
            <h1 className="txn-id mono">{transaction_id}</h1>
            <span className={`chip ${status}`}>{status}</span>
          </div>
          <div style={{ textAlign: "right" }}>
            <button className="btn btn-primary" onClick={onRefundClick} disabled={blocked}>
              Initiate refund
            </button>
            {blocked && blockReason && <div className="disabled-reason">{blockReason}</div>}
          </div>
        </div>

        <div className="kv">
          <div><div className="k">Customer</div><div className="v mono">{user_id}</div></div>
          <div><div className="k">Merchant</div><div className="v mono">{merchant_id}</div></div>
          <div><div className="k">Amount</div><div className="v mono">{money(amount)} {currency}</div></div>
          <div><div className="k">Method</div><div className="v">{payment_method}</div></div>
          <div><div className="k">Created</div><div className="v">{dateTime(created_at)}</div></div>
        </div>

        {/* Signature element: refundable balance gauge */}
        <div className="gauge-wrap">
          <div className="gauge-legend">
            <span><span className="dot refunded" />Refunded</span>
            <span><span className="dot remaining" />Remaining refundable</span>
          </div>
          <div className="gauge" role="img"
               aria-label={`Refunded ${money(total_refunded)} of ${money(amount)}`}>
            <div className="seg seg-refunded" style={{ width: `${refundedPct}%` }} />
            <div className="seg seg-remaining" style={{ width: `${remainingPct}%` }} />
          </div>
          <div className="gauge-figures">
            <span>Refunded <span className="mono">{money(total_refunded)}</span></span>
            <span className="big mono">{money(remaining_refundable)} <span style={{fontWeight:400,fontSize:13}}>left</span></span>
          </div>
        </div>
      </section>

      <section className="panel">
        <h2>Refund history</h2>
        {refunds.length === 0 ? (
          <div className="empty">No refunds yet for this transaction.</div>
        ) : (
          <table className="ledger">
            <thead>
              <tr><th>Refund ID</th><th>Amount</th><th>Status</th><th>Reason</th><th>By</th><th>When</th></tr>
            </thead>
            <tbody>
              {refunds.map((r) => (
                <tr key={r.refund_id}>
                  <td className="mono">{r.refund_id}</td>
                  <td className="mono">{money(r.amount)}</td>
                  <td><span className={`chip ${r.status}`}>{r.status}</span></td>
                  <td>{r.reason}</td>
                  <td className="mono">{r.created_by}</td>
                  <td>{dateTime(r.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </>
  );
}
