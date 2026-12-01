import { createHash } from "node:crypto";

const ALLOWED_EVENT_TYPES = new Set([
  "checkout.session.completed",
  "checkout.session.async_payment_succeeded",
  "payment_intent.succeeded",
  "invoice.paid",
  "customer.subscription.updated",
  "customer.subscription.deleted"
]);

const ALLOWED_METADATA_KEYS = new Set([
  "source",
  "campaign",
  "product_key",
  "stream_key",
  "plan"
]);

function asId(value) {
  if (typeof value === "string") return value.slice(0, 200);
  if (value && typeof value.id === "string") return value.id.slice(0, 200);
  return null;
}

function asAmount(object) {
  for (const key of ["amount_total", "amount_paid", "amount_received", "amount_due", "amount"]) {
    const value = object?.[key];
    if (Number.isSafeInteger(value) && value >= 0) return value;
  }
  return null;
}

function safeMetadata(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return {};
  const result = {};
  for (const [key, raw] of Object.entries(value)) {
    if (!ALLOWED_METADATA_KEYS.has(key) || typeof raw !== "string") continue;
    const clean = raw.trim().slice(0, 120);
    if (clean) result[key] = clean;
  }
  return result;
}

export function summarizeStripeEvent(event) {
  if (!event || typeof event.id !== "string" || typeof event.type !== "string") {
    throw new TypeError("A Stripe event id and type are required");
  }
  const object = event.data?.object ?? {};
  const summary = {
    event_id: event.id.slice(0, 255),
    event_type: event.type.slice(0, 120),
    occurred_at: Number.isSafeInteger(event.created) ? new Date(event.created * 1000).toISOString() : null,
    status: ALLOWED_EVENT_TYPES.has(event.type) ? "received" : "ignored",
    amount: asAmount(object),
    currency: typeof object.currency === "string" && /^[a-z]{3}$/i.test(object.currency)
      ? object.currency.toLowerCase()
      : null,
    customer_ref: asId(object.customer),
    metadata: safeMetadata(object.metadata)
  };
  return summary;
}

export function sha256Hex(rawBody) {
  return createHash("sha256").update(rawBody).digest("hex");
}

export function acceptEventOnce(eventId, seenIds) {
  if (seenIds.has(eventId)) return false;
  seenIds.add(eventId);
  return true;
}
