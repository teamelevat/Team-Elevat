# Hermes Agent Studio — AGI Control Plane Bootstrap

This is a deliberately small, fail-closed deployment foundation. It is **not AGI** and does not execute agents, commands, browser actions, or file operations.

## Endpoints
- `GET /healthz`: public process health check; contains no secrets.
- `GET /readyz`: reports whether API authentication is configured and whether backends are connected.
- `GET /v1/status`: authenticated status endpoint; requires `Authorization: Bearer <STUDIO_API_TOKEN>`.

OpenAPI/docs routes are disabled in this bootstrap. No credentials are committed. Agent execution and model connections remain disabled until separately configured, reviewed, and tested.

## Render
The accompanying `render.yaml` specifies a free Ohio web service with auto-deploy disabled and a manually supplied `STUDIO_API_TOKEN`. Do not enable public agent execution. Set the secret in Render's Environment page before using authenticated endpoints.

## Local tests
```sh
python -m pip install -r requirements.txt pytest
pytest -q
```

## Next integration gates
1. Configure a strong API token outside source control.
2. Establish private Mac connectivity (e.g. a Tailscale-protected bridge); never expose Ollama/LocalAI directly to the public internet.
3. Add authenticated, allow-listed model adapters.
4. Add per-action approval, audit logs, rate limits, and bounded execution.
5. Test and review before enabling any tool execution.
