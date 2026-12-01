import unittest

from execution_policy import get_execution_policy


class ExecutionPolicyTests(unittest.TestCase):
    def test_execution_fails_closed_without_worker(self):
        policy = get_execution_policy()
        self.assertFalse(policy["execution_enabled"])
        self.assertFalse(policy["worker_connected"])
        self.assertEqual(policy["mode"], "restricted")

    def test_only_read_only_inspection_is_in_allowed_class(self):
        policy = get_execution_policy()
        self.assertEqual(policy["allowed_action_classes"], ["read_only_inspection"])

    def test_high_impact_actions_require_approval(self):
        policy = get_execution_policy()
        for action in ("file_write", "shell_command", "deployment", "spending", "external_publish"):
            self.assertIn(action, policy["approval_required_for"])

    def test_dangerous_capabilities_are_always_denied(self):
        policy = get_execution_policy()
        for action in ("arbitrary_shell", "secret_export", "credential_logging",
                       "unbounded_code_execution", "unsupervised_production_mutation"):
            self.assertIn(action, policy["always_denied"])

    def test_returned_policy_cannot_mutate_source_policy(self):
        first = get_execution_policy()
        first["allowed_action_classes"].append("arbitrary_shell")
        self.assertEqual(get_execution_policy()["allowed_action_classes"], ["read_only_inspection"])


if __name__ == "__main__":
    unittest.main()
