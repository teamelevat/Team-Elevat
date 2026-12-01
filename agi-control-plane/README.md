# Hermes Agent Studio — AGI Control Plane

This is a deliberately small, fail-closed control-plane foundation. It is **not AGI** and does not execute agents, commands, browser actions, or file operations.

## Endpoints
- `GET /`: public service metadata; no secrets.
- `GET /healthz`: public process health check.
- `GET /readyz`: reports API-auth configuration, execution mode, and worker connectivity.
- `GET /v1/status`: authenticated status; requires `Authorization: Bearer <STUDIO_API_TOKEN>`.
- `GET /v1/execution-policy`: authenticated policy and activation requirements.

OpenAPI/docs routes are disabled. No credentials are committed.

## Restricted execution policy
The policy is **restricted but not active**. Execution remains disabled because no isolated worker or authenticated worker channel is connected. The API does not accept arbitrary commands and has no shell, file-write, browser, or deployment executor.

- Default permission: read-only inspection.
- File writes, shell commands, deployments, spending, publishing, and account/permission changes require explicit per-action approval.
- Secret export, credential logging, arbitrary shell, unbounded code execution, and unsupervised production mutations are denied.
- A durable audit trail, bounded runtime, rate limits, and verified emergency stop are required before activation.

The policy endpoint is descriptive; it is not an execution interface. Do not set an execution-enabled flag until every activation requirement is implemented and tested.

## Local tests
Run from this directory:
```sh
python -m unittest -v test_execution_policy.py
```

## Activation gates
1. Deploy an isolated worker with a narrowly scoped identity.
2. Establish an authenticated private worker channel.
3. Enforce tool and argument allowlists at the worker boundary.
4. Require explicit approval for each consequential action.
5. Add durable, tamper-evident audit storage.
6. Add rate limits, task timeouts, resource limits, and emergency stop.
7. Add integration tests proving denied actions cannot execute.
8. Verify the full path before reporting execution as enabled.

## Render
The accompanying `render.yaml` specifies a free Ohio web service with auto-deploy disabled and a manually supplied `STUDIO_API_TOKEN`. Keep secrets in Render's secret environment settings. Do not expose Ollama or LocalAI directly to the public internet.
