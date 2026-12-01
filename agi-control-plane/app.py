"""Minimal, fail-closed API foundation for Hermes Agent Studio.

This bootstrap intentionally exposes no shell, file, browser, or agent-execution
capabilities. Those require authenticated adapters and explicit approval gates.
"""
import hmac
import os
from fastapi import Depends, FastAPI, Header, HTTPException, status
from execution_policy import get_execution_policy

app = FastAPI(
    title="Hermes Agent Studio Control Plane",
    version="0.2.0",
    description="Restricted execution policy; worker activation remains fail-closed.",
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
    policy = get_execution_policy()
    return {
        "service": "Hermes Agent Studio Control Plane",
        "status": "online",
        "version": app.version,
        "health": "/healthz",
        "readiness": "/readyz",
        "status_endpoint": "/v1/status",
        "execution_policy_endpoint": "/v1/execution-policy",
        "agent_execution_enabled": policy["execution_enabled"],
        "execution_mode": policy["mode"],
    }


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "hermes-agent-studio-control-plane", "version": app.version}


@app.get("/readyz")
def readyz():
    configured = bool(os.getenv("STUDIO_API_TOKEN"))
    policy = get_execution_policy()
    return {
        "status": "ready" if configured else "configuration_required",
        "api_auth_configured": configured,
        "agent_execution_enabled": policy["execution_enabled"],
        "execution_mode": policy["mode"],
        "worker_connected": policy["worker_connected"],
        "model_backends_connected": False,
    }


@app.get("/v1/status", dependencies=[Depends(require_api_token)])
def status_summary():
    policy = get_execution_policy()
    return {
        "service": "hermes-agent-studio-control-plane",
        "version": app.version,
        "agent_execution_enabled": policy["execution_enabled"],
        "execution_mode": policy["mode"],
        "worker_connected": policy["worker_connected"],
        "model_backends": {
            "ollama": "not_connected",
            "localai": "not_connected",
            "cloud": "not_configured",
        },
        "approval_required_for_actions": True,
    }


@app.get("/v1/execution-policy", dependencies=[Depends(require_api_token)])
def execution_policy():
    """Expose the active restrictions to authenticated operators."""
    return get_execution_policy()
