"""Minimal, fail-closed API foundation for Hermes Agent Studio.

This bootstrap intentionally exposes no shell, file, browser, or agent-execution
capabilities. Those require authenticated adapters and explicit approval gates.
"""
import hmac
import os
from fastapi import Depends, FastAPI, Header, HTTPException, status

app = FastAPI(
    title="Hermes Agent Studio Control Plane",
    version="0.1.0",
    description="Secure bootstrap API. Agent execution is intentionally disabled.",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


def require_api_token(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("STUDIO_API_TOKEN", "")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Control plane is not configured with an API token.",
        )
    scheme, _, supplied = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid bearer token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.get("/")
def root():
    return {
        "service": "Hermes Agent Studio Control Plane",
        "status": "online",
        "version": app.version,
        "health": "/healthz",
        "readiness": "/readyz",
        "status_endpoint": "/v1/status",
        "agent_execution_enabled": False,
    }


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "hermes-agent-studio-control-plane", "version": app.version}


@app.get("/readyz")
def readyz():
    configured = bool(os.getenv("STUDIO_API_TOKEN"))
    return {
        "status": "ready" if configured else "configuration_required",
        "api_auth_configured": configured,
        "agent_execution_enabled": False,
        "model_backends_connected": False,
    }


@app.get("/v1/status", dependencies=[Depends(require_api_token)])
def status_summary():
    return {
        "service": "hermes-agent-studio-control-plane",
        "version": app.version,
        "agent_execution_enabled": False,
        "model_backends": {
            "ollama": "not_connected",
            "localai": "not_connected",
            "cloud": "not_configured",
        },
        "approval_required_for_actions": True,
    }
