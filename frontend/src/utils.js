// Format helpers. Amounts are integer rupees.
export const inr = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 0,
});

export function money(n) {
  return inr.format(n ?? 0);
}

export function dateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Generate an idempotency key once per refund attempt.
export function newIdempotencyKey() {
  if (crypto?.randomUUID) return `refund-${crypto.randomUUID()}`;
  return `refund-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}
