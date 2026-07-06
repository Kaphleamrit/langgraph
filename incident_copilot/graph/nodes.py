"""LangGraph node implementations for the incident workflow."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from langgraph.types import interrupt

from incident_copilot.config import Settings, settings
from incident_copilot.graph.state import IncidentGraphState
from incident_copilot.models.domain import (
    ApprovalDecision,
    ApprovalRequest,
    AuditEvent,
    EvidenceItem,
    IncidentLifecycleStatus,
    IncidentReport,
    NormalizedIncident,
    ServiceContext,
    TokenUsage,
    VerificationResult,
)
from incident_copilot.models.fake_gateway import FakeModelGateway
from incident_copilot.rag.repository import RunbookRepository
from incident_copilot.tools.registry import evaluate_policy, execute_action, query_deployments, query_logs, query_metrics, query_service_catalog, query_tickets


def audit(event_type: str, message: str, actor: str = "graph", **metadata: Any) -> list[AuditEvent]:
    return [AuditEvent(event_type=event_type, message=message, actor=actor, metadata=metadata)]


def now() -> datetime:
    return datetime.now(timezone.utc)


async def validate_incident(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["incident"]
    timestamp = now()
    normalized = NormalizedIncident(**incident.model_dump(), normalized_at=timestamp)
    return {
        "normalized_incident": normalized,
        "tenant_id": state.get("tenant_id", "demo-tenant"),
        "user_id": state.get("user_id", incident.reported_by),
        "thread_id": state.get("thread_id", f"thread-{incident.incident_id}"),
        "run_id": state.get("run_id", str(uuid4())),
        "correlation_id": state.get("correlation_id", str(uuid4())),
        "lifecycle_status": IncidentLifecycleStatus.RECEIVED,
        "investigation_iteration": 0,
        "remediation_attempt": 0,
        "llm_call_count": 0,
        "tool_call_count": 0,
        "token_usage": TokenUsage(),
        "cost_estimate": Decimal("0"),
        "started_at": state.get("started_at", timestamp),
        "updated_at": timestamp,
        "completed_at": None,
        "audit_events": audit("incident.validated", "Incident input validated and normalized."),
    }


async def initialize_context(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    catalog = await query_service_catalog({"service_name": incident.service_name})
    service_context = ServiceContext(service_name=incident.service_name, **catalog)
    evidence = EvidenceItem(
        evidence_id="EV-INCIDENT-001",
        source_type="incident",
        source_reference=incident.incident_id,
        observed_at=incident.reported_at,
        summary=f"{incident.title}: {incident.description}",
        raw_excerpt=incident.description,
        reliability="medium",
    )
    catalog_evidence = EvidenceItem(
        evidence_id="EV-CATALOG-001",
        source_type="service_catalog",
        source_reference=incident.service_name,
        observed_at=None,
        summary=f"{incident.service_name} is owned by {service_context.owner_team}.",
        raw_excerpt=str(catalog),
        reliability="high",
    )
    return {
        "service_context": service_context,
        "evidence": [evidence, catalog_evidence],
        "tool_call_count": state.get("tool_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("context.initialized", "Service context loaded.", service=incident.service_name),
    }


async def triage_subgraph(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    model = FakeModelGateway()
    triage = await model.triage(incident.title, incident.description, incident.service_name)
    return {
        "triage_result": triage,
        "lifecycle_status": IncidentLifecycleStatus.TRIAGED,
        "llm_call_count": state.get("llm_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("triage.completed", "Incident triaged.", severity=triage.severity, category=triage.category),
    }


async def gather_evidence(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    log_result = await query_logs({"service_name": incident.service_name})
    metric_result = await query_metrics({"service_name": incident.service_name})
    deployment_result = await query_deployments({"service_name": incident.service_name})
    ticket_result = await query_tickets({"service_name": incident.service_name})
    evidence = [
        EvidenceItem(
            evidence_id="EV-LOG-001",
            source_type="logs",
            source_reference="mock.query_logs",
            observed_at=now(),
            summary=log_result["summary"],
            raw_excerpt=log_result["excerpt"],
            reliability="high",
        ),
        EvidenceItem(
            evidence_id="EV-METRIC-001",
            source_type="metrics",
            source_reference="mock.query_metrics",
            observed_at=now(),
            summary="HTTP 500 rate, latency, and pool utilization are elevated.",
            raw_excerpt=str(metric_result),
            reliability="high",
        ),
        EvidenceItem(
            evidence_id="EV-METRIC-DBCPU-001",
            source_type="metrics",
            source_reference="mock.query_metrics",
            observed_at=now(),
            summary="Database CPU did not increase with application failures.",
            raw_excerpt=f"db_cpu={metric_result['db_cpu']}",
            reliability="high",
        ),
        EvidenceItem(
            evidence_id="EV-DEPLOY-001",
            source_type="deployment",
            source_reference=deployment_result["change_id"],
            observed_at=now(),
            summary=deployment_result["summary"],
            raw_excerpt=str(deployment_result),
            reliability="high",
        ),
        EvidenceItem(
            evidence_id="EV-TICKET-001",
            source_type="ticket",
            source_reference=ticket_result["related_ticket"],
            observed_at=None,
            summary=ticket_result["summary"],
            raw_excerpt=str(ticket_result),
            reliability="medium",
        ),
    ]
    return {
        "evidence": evidence,
        "lifecycle_status": IncidentLifecycleStatus.INVESTIGATING,
        "tool_call_count": state.get("tool_call_count", 0) + 4,
        "updated_at": now(),
        "audit_events": audit("evidence.gathered", "Mock enterprise evidence gathered.", count=len(evidence)),
    }


async def retrieve_runbooks(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    repository = RunbookRepository()
    documents = await repository.search(
        state.get("tenant_id", "demo-tenant"),
        f"{incident.service_name} database connection pool timeout",
        settings.max_retrieved_runbook_chunks,
    )
    evidence = [
        EvidenceItem(
            evidence_id="EV-RUNBOOK-001",
            source_type="runbook",
            source_reference=document.source_uri,
            observed_at=None,
            summary=document.title,
            raw_excerpt=document.content,
            reliability="high",
        )
        for document in documents
    ]
    return {
        "retrieved_documents": documents,
        "evidence": evidence,
        "updated_at": now(),
        "audit_events": audit("runbooks.retrieved", "Runbooks retrieved with citations.", count=len(documents)),
    }


async def evidence_join(state: IncidentGraphState) -> dict[str, Any]:
    return {"updated_at": now(), "audit_events": audit("evidence.joined", "Evidence and runbook retrieval joined.")}


async def generate_hypotheses(state: IncidentGraphState) -> dict[str, Any]:
    model = FakeModelGateway()
    hypotheses = await model.hypotheses(state.get("evidence", []))
    return {
        "hypotheses": hypotheses,
        "llm_call_count": state.get("llm_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("hypotheses.generated", "Root-cause hypotheses generated.", count=len(hypotheses)),
    }


async def gather_additional_evidence(state: IncidentGraphState) -> dict[str, Any]:
    iteration = state.get("investigation_iteration", 0) + 1
    return {
        "investigation_iteration": iteration,
        "warnings": [f"Additional evidence iteration {iteration} collected no new source in demo mode."],
        "updated_at": now(),
        "audit_events": audit("evidence.additional", "Additional evidence loop executed.", iteration=iteration),
    }


async def produce_diagnosis(state: IncidentGraphState) -> dict[str, Any]:
    model = FakeModelGateway()
    incident = state["normalized_incident"]
    diagnosis = await model.diagnosis(state.get("hypotheses", []), state.get("evidence", []), incident.customer_impact)
    return {
        "diagnosis": diagnosis,
        "lifecycle_status": IncidentLifecycleStatus.DIAGNOSED,
        "llm_call_count": state.get("llm_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("diagnosis.produced", "Evidence-grounded diagnosis produced."),
    }


async def create_remediation_plan(state: IncidentGraphState) -> dict[str, Any]:
    model = FakeModelGateway()
    plan = await model.remediation_plan()
    return {
        "remediation_plan": plan,
        "llm_call_count": state.get("llm_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("remediation.plan_created", "Remediation plan created.", plan_version=plan.plan_version),
    }


async def policy_and_risk_review(state: IncidentGraphState) -> dict[str, Any]:
    plan = state["remediation_plan"]
    assessment = evaluate_policy(plan.actions)
    return {
        "risk_assessment": assessment,
        "updated_at": now(),
        "audit_events": audit("policy.reviewed", "Plan policy and risk review completed.", safe=assessment.safe_to_continue),
    }


async def human_approval(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    plan = state["remediation_plan"]
    risk = state["risk_assessment"]
    approval = state.get("approval_request") or ApprovalRequest(
        request_id=str(uuid4()),
        incident_id=incident.incident_id,
        plan=plan,
        risk_assessment=risk,
        requested_at=now(),
        expires_at=now() + timedelta(minutes=settings.approval_ttl_minutes),
    )
    decision_payload = interrupt(approval.model_dump(mode="json"))
    decision = ApprovalDecision.model_validate(decision_payload)
    return {
        "approval_request": approval,
        "approval_decision": decision,
        "lifecycle_status": IncidentLifecycleStatus.EXECUTING if decision.decision == "approved" else IncidentLifecycleStatus.AWAITING_MANUAL_ACTION,
        "updated_at": now(),
        "audit_events": audit("approval.decided", f"Approval decision recorded: {decision.decision}.", actor=decision.decided_by),
    }


async def validate_edited_plan(state: IncidentGraphState) -> dict[str, Any]:
    decision = state["approval_decision"]
    if decision and decision.edited_plan:
        return {
            "remediation_plan": decision.edited_plan,
            "updated_at": now(),
            "audit_events": audit("approval.edited_plan_validated", "Edited plan accepted for policy review."),
        }
    return {"warnings": ["Edited approval decision did not include an edited plan."]}


async def handle_rejection(state: IncidentGraphState) -> dict[str, Any]:
    decision = state.get("approval_decision")
    reason = decision.reason if decision else "No approval decision was provided."
    return {
        "lifecycle_status": IncidentLifecycleStatus.AWAITING_MANUAL_ACTION,
        "warnings": [f"Remediation rejected: {reason}"],
        "updated_at": now(),
        "audit_events": audit("approval.rejected", "Human rejected remediation plan.", reason=reason),
    }


async def execute_read_only_steps(state: IncidentGraphState) -> dict[str, Any]:
    return {
        "updated_at": now(),
        "audit_events": audit("remediation.read_only", "No write actions were required."),
    }


async def execute_remediation(state: IncidentGraphState) -> dict[str, Any]:
    plan = state["remediation_plan"]
    results = []
    for action in plan.actions:
        if action.action_type == "write":
            results.append(await execute_action(action))
    return {
        "execution_results": results,
        "remediation_attempt": state.get("remediation_attempt", 0) + 1,
        "tool_call_count": state.get("tool_call_count", 0) + len(results),
        "updated_at": now(),
        "audit_events": audit("remediation.executed", "Approved mock remediation tools executed.", count=len(results)),
    }


async def verify_outcome(state: IncidentGraphState) -> dict[str, Any]:
    after = bool(state.get("execution_results"))
    metrics = await query_metrics({"after_remediation": after})
    resolved = metrics["http_500_rate"] < 0.01 and metrics["p95_latency_ms"] < 500 and metrics["pool_utilization"] < 0.7
    verification = VerificationResult(
        status="RESOLVED" if resolved else "NOT_RESOLVED",
        observations=[
            "HTTP 500 rate returned below 1%." if resolved else "HTTP 500 rate remains elevated.",
            "P95 latency returned below 500 ms." if resolved else "P95 latency remains elevated.",
            "Connection-pool utilization stabilized below 70%." if resolved else "Connection-pool utilization remains high.",
        ],
        confidence=0.91 if resolved else 0.42,
    )
    return {
        "verification_result": verification,
        "lifecycle_status": IncidentLifecycleStatus.VERIFYING,
        "tool_call_count": state.get("tool_call_count", 0) + 1,
        "updated_at": now(),
        "audit_events": audit("verification.completed", "Post-remediation metrics checked.", status=verification.status),
    }


async def escalate(state: IncidentGraphState) -> dict[str, Any]:
    return {
        "lifecycle_status": IncidentLifecycleStatus.ESCALATED,
        "updated_at": now(),
        "audit_events": audit("incident.escalated", "Workflow escalated because automation could not safely continue."),
    }


async def final_report(state: IncidentGraphState) -> dict[str, Any]:
    incident = state["normalized_incident"]
    triage = state.get("triage_result")
    diagnosis = state.get("diagnosis")
    verification = state.get("verification_result")
    status = (
        IncidentLifecycleStatus.RESOLVED
        if verification and verification.status == "RESOLVED"
        else state.get("lifecycle_status", IncidentLifecycleStatus.ESCALATED)
    )
    report = IncidentReport(
        incident_id=incident.incident_id,
        status=status,
        severity=triage.severity if triage else "UNKNOWN",
        executive_summary=(
            "Checkout failures increased after a payments-api configuration deployment reduced "
            "the database connection pool below required service capacity."
        ),
        probable_root_cause=diagnosis.probable_root_cause if diagnosis else "Manual investigation required.",
        confidence=diagnosis.confidence if diagnosis else 0.0,
        supporting_evidence_ids=diagnosis.supporting_evidence_ids if diagnosis else [],
        actions_executed=[
            {"action_id": result.action_id, "title": result.action_id, "status": result.status}
            for result in state.get("execution_results", [])
        ],
        verification=verification,
        remaining_risks=["Connection-pool sizing is not currently protected by deployment validation."],
        follow_up_actions=[
            "Add configuration validation to the deployment pipeline.",
            "Create an alert for sustained connection-pool utilization above 85%.",
            "Document expected pool size by environment.",
        ],
    )
    return {
        "final_report": report,
        "lifecycle_status": status,
        "completed_at": now(),
        "updated_at": now(),
        "audit_events": audit("report.finalized", "Final incident report generated.", status=status),
    }

