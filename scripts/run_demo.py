"""Run the full demo incident through interrupt, approval, execution, and report."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from langgraph.types import Command

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from incident_copilot.graph.builder import build_graph
from incident_copilot.models.domain import ApprovalDecision, IncidentInput


def demo_incident() -> IncidentInput:
    return IncidentInput(
        incident_id="INC-1001",
        title="Checkout failures after payments-api deployment",
        description="Users report checkout failures, increasing HTTP 500s, high latency, and database connection timeouts.",
        service_name="payments-api",
        environment="production",
        severity_hint="SEV2",
        reported_at=datetime.now(timezone.utc),
        reported_by="demo-user",
        customer_impact="Customers cannot reliably complete checkout.",
        log_queries=["payments-api connection timeout"],
        metric_queries=["http 500 rate", "p95 latency", "db pool utilization"],
        recent_change_ids=["CHG-441"],
        tags={"scenario": "connection-pool-regression"},
    )


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--decision", choices=["approved", "rejected"], default="approved")
    args = parser.parse_args()

    graph = build_graph()
    incident = demo_incident()
    thread_id = f"thread-{incident.incident_id}"
    config = {"configurable": {"thread_id": thread_id}}
    print("Submitting INC-1001 and streaming node progress...")
    first_result = await graph.ainvoke(
        {"incident": incident, "tenant_id": "demo-tenant", "user_id": "demo-user", "thread_id": thread_id},
        config=config,
    )
    interrupt_values = first_result.get("__interrupt__", ())
    if not interrupt_values:
        raise RuntimeError("expected approval interrupt")
    approval = interrupt_values[0].value
    print("Graph paused for human approval.")
    print(json.dumps(approval, indent=2, default=str))
    print("Approve with:")
    print("python scripts/run_demo.py --decision approved")
    print("Reject with:")
    print("python scripts/run_demo.py --decision rejected")

    decision = ApprovalDecision(
        decision=args.decision,
        decided_by="incident-commander",
        reason="Demo approval." if args.decision == "approved" else "Prefer manual remediation during business hours.",
        decided_at=datetime.now(timezone.utc),
    )
    final_result = await graph.ainvoke(Command(resume=decision.model_dump(mode="json")), config=config)
    report = final_result["final_report"]
    print("Final report:")
    print(json.dumps(report.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
