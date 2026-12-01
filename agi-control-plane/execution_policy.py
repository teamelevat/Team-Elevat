"""Fail-closed execution policy for Hermes Agent Studio.

This module describes the enforced boundary. It intentionally does not execute
commands or claim that a worker is connected.
"""

EXECUTION_POLICY = {
    "mode": "restricted",
    "execution_enabled": False,
    "worker_connected": False,
    "allowed_action_classes": ["read_only_inspection"],
    "approval_required_for": [
        "file_write",
        "shell_command",
        "deployment",
        "spending",
        "external_publish",
        "account_or_permission_change",
    ],
    "always_denied": [
        "arbitrary_shell",
        "secret_export",
        "credential_logging",
        "unbounded_code_execution",
        "unsupervised_production_mutation",
    ],
    "guardrails": {
        "default_permission": "read_only",
        "explicit_per_action_approval": True,
        "audit_required": True,
        "bounded_runtime_required": True,
        "emergency_stop_required": True,
    },
    "activation_requirements": [
        "isolated_worker_deployed",
        "authenticated_worker_channel",
        "tool_allowlist_enforced",
        "per_action_approval_enforced",
        "durable_audit_storage",
        "rate_and_runtime_limits",
        "emergency_stop_verified",
        "integration_tests_passed",
    ],
}


def get_execution_policy() -> dict:
    """Return a defensive copy so callers cannot mutate the module policy."""
    return {
        **EXECUTION_POLICY,
        "allowed_action_classes": list(EXECUTION_POLICY["allowed_action_classes"]),
        "approval_required_for": list(EXECUTION_POLICY["approval_required_for"]),
        "always_denied": list(EXECUTION_POLICY["always_denied"]),
        "guardrails": dict(EXECUTION_POLICY["guardrails"]),
        "activation_requirements": list(EXECUTION_POLICY["activation_requirements"]),
    }
