"""Allowlisted mock tools and execution policy."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Awaitable, Callable

from pydantic import BaseModel

from incident_copilot.models.domain import (
    RemediationAction,
    RiskAssessment,
    ToolExecutionResult,
)


class ToolDefinition(BaseModel):
    name: str
    action_type: str
    state_changing: bool
    handler: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]

    model_config = {"arbitrary_types_allowed": True}


async def query_logs(arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": "payments-api logs show database connection timeout errors and HTTP 500 responses.",
        "excerpt": "ERROR db connection timeout; checkout failed with HTTP 500",
    }


async def query_metrics(arguments: dict[str, Any]) -> dict[str, Any]:
    after = arguments.get("after_remediation", False)
    if after:
        return {"http_500_rate": 0.004, "p95_latency_ms": 420, "pool_utilization": 0.62, "db_cpu": 0.41}
    return {"http_500_rate": 0.12, "p95_latency_ms": 1800, "pool_utilization": 0.99, "db_cpu": 0.42}


async def query_deployments(arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        "change_id": "CHG-441",
        "summary": "payments-api deployment reduced DB_POOL_SIZE from 40 to 8 about 15 minutes before the incident.",
    }


async def query_service_catalog(arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        "owner_team": "payments-platform",
        "tier": "tier-1",
        "dependencies": ["postgres", "checkout-api"],
        "runbook_tags": ["database", "connection-pool", "payments"],
    }


async def query_tickets(arguments: dict[str, Any]) -> dict[str, Any]:
    return {"related_ticket": "PAY-1882", "summary": "Prior incident involved undersized DB pool."}


async def update_config(arguments: dict[str, Any]) -> dict[str, Any]:
    return {"changed": True, "service_name": arguments["service_name"], "key": arguments["key"], "value": arguments["value"]}


async def restart_service(arguments: dict[str, Any]) -> dict[str, Any]:
    return {"restarted": True, "service_name": arguments["service_name"], "instances": 4}


def build_default_registry() -> dict[str, ToolDefinition]:
    return {
        "mock.query_logs": ToolDefinition(name="mock.query_logs", action_type="read", state_changing=False, handler=query_logs),
        "mock.query_metrics": ToolDefinition(name="mock.query_metrics", action_type="read", state_changing=False, handler=query_metrics),
        "mock.query_deployments": ToolDefinition(name="mock.query_deployments", action_type="read", state_changing=False, handler=query_deployments),
        "mock.query_service_catalog": ToolDefinition(name="mock.query_service_catalog", action_type="read", state_changing=False, handler=query_service_catalog),
        "mock.query_tickets": ToolDefinition(name="mock.query_tickets", action_type="read", state_changing=False, handler=query_tickets),
        "mock.update_config": ToolDefinition(name="mock.update_config", action_type="write", state_changing=True, handler=update_config),
        "mock.restart_service": ToolDefinition(name="mock.restart_service", action_type="write", state_changing=True, handler=restart_service),
    }


def evaluate_policy(actions: list[RemediationAction]) -> RiskAssessment:
    registry = build_default_registry()
    prohibited = [action.tool_name for action in actions if action.tool_name not in registry]
    shell_like = [
        action.action_id
        for action in actions
        if any(token in str(action.tool_arguments).lower() for token in [";", "&&", "|", "powershell", "cmd.exe", "bash"])
    ]
    contains_write = any(action.action_type == "write" or registry.get(action.tool_name, None) and registry[action.tool_name].state_changing for action in actions)
    violations = []
    if prohibited:
        violations.append("Plan references tools outside the allowlist.")
    if shell_like:
        violations.append("Plan includes shell-like tool arguments.")
    return RiskAssessment(
        overall_risk="medium" if contains_write else "low",
        contains_write_actions=contains_write,
        prohibited_actions=prohibited,
        policy_violations=violations,
        requires_human_approval=contains_write,
        approval_reason="Production write actions require explicit human approval." if contains_write else "Read-only plan.",
        safe_to_continue=not prohibited and not shell_like,
    )


async def execute_action(action: RemediationAction) -> ToolExecutionResult:
    registry = build_default_registry()
    started_at = datetime.now(timezone.utc)
    idempotency_key = sha256(f"{action.action_id}:{action.tool_name}:{action.tool_arguments}".encode()).hexdigest()
    tool = registry.get(action.tool_name)
    if tool is None:
        status = "FAILED"
        output = {"error": "tool is not allowlisted"}
    elif tool.state_changing and action.action_type != "write":
        status = "FAILED"
        output = {"error": "state-changing tool declared as read"}
    else:
        output = await tool.handler(action.tool_arguments)
        status = "SUCCESS"
    return ToolExecutionResult(
        action_id=action.action_id,
        tool_name=action.tool_name,
        status=status,
        output=output,
        started_at=started_at,
        completed_at=datetime.now(timezone.utc),
        idempotency_key=idempotency_key,
    )

