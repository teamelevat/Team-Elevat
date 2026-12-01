# Hermes revenue test runner

This directory contains offline contract tests for the Stripe revenue-ingestion safety rules. It is deliberately isolated from the Render application, Supabase projects, Stripe accounts, and all production credentials.

## Run locally

Requires Node.js 22 or newer:

```sh
cd revenue-test-runner
npm test
```

## Scope

The tests cover minimized event summaries, allow-listed metadata, personal/payment-data exclusion, SHA-256 digest shape, duplicate-event handling, and malformed input rejection.

These are contract tests for the ingestion design. They do **not** invoke a live Stripe endpoint, Supabase database, Render service, fulfillment worker, or agent execution path. A separate disposable Supabase/Stripe test-mode integration environment is required for those checks.

No secrets are required. Do not add production credentials to this runner.
