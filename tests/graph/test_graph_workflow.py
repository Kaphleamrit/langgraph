from datetime import datetime, timezone
import unittest

from langgraph.types import Command

from incident_copilot.graph.builder import build_graph
from incident_copilot.models.domain import ApprovalDecision, IncidentInput, IncidentLifecycleStatus


def incident() -> IncidentInput:
    return IncidentInput(
        incident_id="INC-1001",
        title="Checkout failures",
        description="HTTP 500s, high latency, and database connection timeouts.",
        service_name="payments-api",
        environment="production",
        reported_at=datetime.now(timezone.utc),
        reported_by="tester",
    )


class GraphWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_approval_path_resolves(self):
        graph = build_graph()
        config = {"configurable": {"thread_id": "test-approved"}}
        first = await graph.ainvoke({"incident": incident(), "thread_id": "test-approved"}, config=config)
        self.assertIn("__interrupt__", first)
        decision = ApprovalDecision(
            decision="approved",
            decided_by="tester",
            reason="ok",
            decided_at=datetime.now(timezone.utc),
        )
        final = await graph.ainvoke(Command(resume=decision.model_dump(mode="json")), config=config)
        self.assertEqual(final["lifecycle_status"], IncidentLifecycleStatus.RESOLVED)
        self.assertEqual(final["final_report"].incident_id, "INC-1001")

    async def test_rejection_path_does_not_execute_tools(self):
        graph = build_graph()
        config = {"configurable": {"thread_id": "test-rejected"}}
        await graph.ainvoke({"incident": incident(), "thread_id": "test-rejected"}, config=config)
        decision = ApprovalDecision(
            decision="rejected",
            decided_by="tester",
            reason="manual only",
            decided_at=datetime.now(timezone.utc),
        )
        final = await graph.ainvoke(Command(resume=decision.model_dump(mode="json")), config=config)
        self.assertEqual(final["lifecycle_status"], IncidentLifecycleStatus.AWAITING_MANUAL_ACTION)
        self.assertEqual(final.get("execution_results", []), [])


if __name__ == "__main__":
    unittest.main()

