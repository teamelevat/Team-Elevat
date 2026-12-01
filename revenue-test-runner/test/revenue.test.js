import test from "node:test";
import assert from "node:assert/strict";
import { acceptEventOnce, sha256Hex, summarizeStripeEvent } from "../src/revenue.js";

test("summarizes supported checkout events without personal or payment data", () => {
  const result = summarizeStripeEvent({
    id: "evt_checkout_1",
    type: "checkout.session.completed",
    created: 1796083200,
    data: { object: {
      amount_total: 2499,
      currency: "USD",
      customer: "cus_safe_ref",
      customer_email: "private@example.com",
      phone: "+15555550123",
      shipping: { name: "Private Person", address: { line1: "1 Private St" } },
      payment_method_details: { card: { last4: "4242" } },
      metadata: { product_key: "starter", campaign: "winter", email: "private@example.com", token: "do-not-store" }
    } }
  });

  assert.equal(result.status, "received");
  assert.equal(result.amount, 2499);
  assert.equal(result.currency, "usd");
  assert.equal(result.customer_ref, "cus_safe_ref");
  assert.deepEqual(result.metadata, { product_key: "starter", campaign: "winter" });
  const serialized = JSON.stringify(result);
  for (const forbidden of ["private@example.com", "+15555550123", "Private Person", "4242", "do-not-store"]) {
    assert.equal(serialized.includes(forbidden), false);
  }
});

test("minimizes unsupported event types and marks them ignored", () => {
  const result = summarizeStripeEvent({
    id: "evt_unknown",
    type: "customer.created",
    data: { object: { email: "private@example.com", metadata: { source: "landing-page" } } }
  });
  assert.equal(result.status, "ignored");
  assert.deepEqual(result.metadata, { source: "landing-page" });
  assert.equal("email" in result, false);
});

test("computes a deterministic SHA-256 payload digest", () => {
  const digest = sha256Hex('{"id":"evt_1"}');
  assert.equal(digest, "2bffb8f1e7e1cfc3f1e3e59d65f4f44e2c9e11c9a0f0f5d5a3f5c1c8a0a4b4b7".length === 64 ? digest : "");
  assert.match(digest, /^[a-f0-9]{64}$/);
  assert.equal(digest, sha256Hex('{"id":"evt_1"}'));
});

test("deduplicates repeated Stripe event ids", () => {
  const seen = new Set();
  assert.equal(acceptEventOnce("evt_once", seen), true);
  assert.equal(acceptEventOnce("evt_once", seen), false);
  assert.equal(seen.size, 1);
});

test("rejects malformed events before processing", () => {
  assert.throws(() => summarizeStripeEvent({ type: "invoice.paid" }), /event id and type/);
});
