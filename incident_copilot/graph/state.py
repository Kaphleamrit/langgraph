"""LangGraph state schema and reducers."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

from incident_copilot.models.domain import (
    ApprovalDecision,
    ApprovalRequest,
    AuditEvent,
    DiagnosisResult,
    EvidenceItem,
    GraphError,
    IncidentInput,
    IncidentLifecycleStatus,
    IncidentReport,
    NormalizedIncident,
    RemediationPlan,
    RetrievedDocument,
    RiskAssessment,
    RootCauseHypothesis,
    ServiceContext,
    TokenUsage,
    ToolExecutionResult,
    TriageResult,
    VerificationResult,
)


def merge_evidence(left: list[EvidenceItem] | None, right: list[EvidenceItem] | None) -> list[EvidenceItem]:
    merged: dict[str, EvidenceItem] = {}
    for item in (left or []) + (right or []):
        merged[item.evidence_id] = item
    return list(merged.values())


def merge_documents(
    left: list[RetrievedDocument] | None,
    right: list[RetrievedDocument] | None,
) -> list[RetrievedDocument]:
    merged: dict[tuple[str, str], RetrievedDocument] = {}
    for item in (left or []) + (right or []):
        merged[(item.document_id, item.chunk_id)] = item
    return list(merged.values())


def append_results(
    left: list[ToolExecutionResult] | None,
    right: list[ToolExecutionResult] | None,
) -> list[ToolExecutionResult]:
    return (left or []) + (right or [])


def append_unique(left: list[str] | None, right: list[str] | None) -> list[str]:
    result: list[str] = []
    for value in (left or []) + (right or []):
        if value not in result:
            result.append(value)
    return result


def append_errors(left: list[GraphError] | None, right: list[GraphError] | None) -> list[GraphError]:
    return (left or []) + (right or [])


def append_audit_events(left: list[AuditEvent] | None, right: list[AuditEvent] | None) -> list[AuditEvent]:
    return (left or []) + (right or [])


class IncidentGraphState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    tenant_id: str
    user_id: str
    thread_id: str
    run_id: str
    correlation_id: str
    incident: IncidentInput
    normalized_incident: NormalizedIncident
    lifecycle_status: IncidentLifecycleStatus
    triage_result: TriageResult
    service_context: ServiceContext
    evidence: Annotated[list[EvidenceItem], merge_evidence]
    retrieved_documents: Annotated[list[RetrievedDocument], merge_documents]
    hypotheses: list[RootCauseHypothesis]
    diagnosis: DiagnosisResult | None
    remediation_plan: RemediationPlan | None
    risk_assessment: RiskAssessment | None
    approval_request: ApprovalRequest | None
    approval_decision: ApprovalDecision | None
    execution_results: Annotated[list[ToolExecutionResult], append_results]
    verification_result: VerificationResult | None
    final_report: IncidentReport | None
    investigation_iteration: int
    remediation_attempt: int
    llm_call_count: int
    tool_call_count: int
    warnings: Annotated[list[str], append_unique]
    errors: Annotated[list[GraphError], append_errors]
    audit_events: Annotated[list[AuditEvent], append_audit_events]
    token_usage: TokenUsage
    cost_estimate: Decimal
    started_at: datetime
    updated_at: datetime
    completed_at: datetime | None

