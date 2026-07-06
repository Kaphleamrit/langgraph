"""FastAPI application for incident submission and approval resume."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

try:
    from fastapi import FastAPI, Header, HTTPException
    from fastapi.responses import StreamingResponse
except ImportError:  # pragma: no cover - lets graph/demo run without API extras installed.
    FastAPI = None  # type: ignore[assignment]
    Header = None  # type: ignore[assignment]
    HTTPException = RuntimeError  # type: ignore[assignment]
    StreamingResponse = None  # type: ignore[assignment]

from langgraph.types import Command

from incident_copilot.graph.builder import graph
from incident_copilot.models.domain import ApprovalDecision, IncidentInput, RunResult


RUN_CONFIGS: dict[str, dict[str, Any]] = {}
RUN_STATES: dict[str, dict[str, Any]] = {}


def require_tenant(authorization: str | None) -> str:
    if authorization != "Bearer demo-token":
        raise HTTPException(status_code=401, detail="invalid token")
    return "demo-tenant"


def create_app():
    if FastAPI is None:
        raise RuntimeError("fastapi is not installed. Run `pip install -r requirements.txt`.")

    app = FastAPI(title="Enterprise Incident Response Copilot")

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready")
    async def ready() -> dict[str, str]:
        return {"status": "ready"}

    @app.post("/incidents", response_model=RunResult)
    async def submit_incident(incident: IncidentInput, authorization: str | None = Header(default=None)):
        tenant_id = require_tenant(authorization)
        thread_id = f"thread-{incident.incident_id}"
        config = {"configurable": {"thread_id": thread_id}}
        RUN_CONFIGS[thread_id] = config
        result = await graph.ainvoke(
            {"incident": incident, "tenant_id": tenant_id, "user_id": incident.reported_by, "thread_id": thread_id},
            config=config,
        )
        RUN_STATES[thread_id] = result
        interrupts = result.get("__interrupt__", ())
        approval = None
        if interrupts:
            approval = interrupts[0].value
        return RunResult(
            run_id=result.get("run_id", thread_id),
            thread_id=thread_id,
            lifecycle_status=result.get("lifecycle_status", "AWAITING_APPROVAL"),
            awaiting_approval=approval,
            final_report=result.get("final_report"),
        )

    @post_resume(app)
    async def resume_run(thread_id: str, decision: ApprovalDecision, authorization: str | None = Header(default=None)):
        require_tenant(authorization)
        config = RUN_CONFIGS.get(thread_id) or {"configurable": {"thread_id": thread_id}}
        result = await graph.ainvoke(Command(resume=decision.model_dump(mode="json")), config=config)
        RUN_STATES[thread_id] = result
        return RunResult(
            run_id=result.get("run_id", thread_id),
            thread_id=thread_id,
            lifecycle_status=result["lifecycle_status"],
            final_report=result.get("final_report"),
        )

    @app.get("/runs/{thread_id}/state")
    async def get_state(thread_id: str, authorization: str | None = Header(default=None)):
        require_tenant(authorization)
        if thread_id not in RUN_CONFIGS:
            raise HTTPException(status_code=404, detail="run not found")
        snapshot = await graph.aget_state(RUN_CONFIGS[thread_id])
        return snapshot.values

    @app.get("/runs/{thread_id}/events")
    async def stream_events(thread_id: str, authorization: str | None = Header(default=None)):
        require_tenant(authorization)

        async def events():
            yield f"event: status\ndata: streaming placeholder for {thread_id}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    return app


def post_resume(app):
    return app.post("/runs/{thread_id}/resume", response_model=RunResult)


app = create_app() if FastAPI is not None else None


def demo_incident() -> IncidentInput:
    return IncidentInput(
        incident_id="INC-1001",
        title="Checkout failures after payments-api deployment",
        description="Users see checkout failures, HTTP 500s, high latency, and database connection timeouts.",
        service_name="payments-api",
        environment="production",
        severity_hint="SEV2",
        reported_at=datetime.now(timezone.utc),
        reported_by="demo-user",
        customer_impact="Customers cannot reliably complete checkout.",
        log_queries=["payments-api errors"],
        metric_queries=["500 rate", "latency", "pool utilization"],
        recent_change_ids=["CHG-441"],
        tags={"demo": "true"},
    )

