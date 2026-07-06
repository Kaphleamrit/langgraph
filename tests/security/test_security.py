import unittest

from incident_copilot.models.domain import RemediationAction
from incident_copilot.tools.registry import evaluate_policy


class SecurityPolicyTests(unittest.TestCase):
    def test_unknown_tool_is_policy_violation(self):
        action = RemediationAction(
            action_id="A",
            title="Bad",
            description="Bad",
            tool_name="shell.exec",
            tool_arguments={"cmd": "restart"},
            action_type="write",
            risk_level="critical",
            expected_result="bad",
            rollback_action=None,
            verification_queries=[],
        )
        assessment = evaluate_policy([action])
        self.assertFalse(assessment.safe_to_continue)
        self.assertIn("shell.exec", assessment.prohibited_actions)

    def test_shell_like_argument_is_policy_violation(self):
        action = RemediationAction(
            action_id="A",
            title="Bad",
            description="Bad",
            tool_name="mock.update_config",
            tool_arguments={"key": "x", "value": "1; powershell"},
            action_type="write",
            risk_level="critical",
            expected_result="bad",
            rollback_action=None,
            verification_queries=[],
        )
        assessment = evaluate_policy([action])
        self.assertFalse(assessment.safe_to_continue)


if __name__ == "__main__":
    unittest.main()

