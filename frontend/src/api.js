// Thin API client. The token is chosen in the UI (demo) and sent as a Bearer.
const BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function request(path, { token, method = "GET", body, idempotencyKey } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;

  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const message = data?.error || data?.detail || `Request failed (${res.status})`;
    const err = new Error(message);
    err.status = res.status;
    err.code = data?.code;
    throw err;
  }
  return data;
}

export const api = {
  me: (token) => request("/api/admin/me", { token }),
  listTransactions: (token) => request("/api/admin/transactions", { token }),
  getTransaction: (token, id) => request(`/api/admin/transactions/${id}`, { token }),
  createRefund: (token, id, body, idempotencyKey) =>
    request(`/api/admin/transactions/${id}/refunds`, {
      token,
      method: "POST",
      body,
      idempotencyKey,
    }),
};
