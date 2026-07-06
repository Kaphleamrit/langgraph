"""Pydantic v2 domain models used by the graph, API, and tests."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class IncidentLifecycleStatus(StrEnum):
    RECEIVED = "RECEIVED"
    TRIAGED = "TRIAGED"
    INVESTIGATING = "INVESTIGATING"
    DIAGNOSED = "DIAGNOSED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    RESOLVED = "RESOLVED"
    ESCALATED = "ESCALATED"
    AWAITING_MANUAL_ACTION = "AWAITING_MANUAL_ACTION"


class IncidentInput(BaseModel):
    incident_id: str
    title: str
    description: str
    service_name: str
    environment: Literal["development", "test", "staging", "production"]
    severity_hint: Literal["SEV1", "SEV2", "SEV3", "SEV4", "UNKNOWN"] = "UNKNOWN"
    reported_at: datetime
    reported_by: str
    customer_impact: str | None = None
    log_queries: list[str] = Field(default_factory=list)
    metric_queries: list[str] = Field(default_factory=list)
    recent_change_ids: list[str] = Field(default_factory=list)
    tags: dict[str, str] = Field(default_factory=dict)

    @field_validator("title", "description", "service_name", "reported_by")
    @classmethod
    def non_empty_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned


class NormalizedIncident(IncidentInput):
    normalized_at: datetime


class TriageResult(BaseModel):
    severity: Literal["SEV1", "SEV2", "SEV3", "SEV4"]
    category: Literal[
        "availability",
        "latency",
        "data_integrity",
        "security",
        "capacity",
        "dependency",
        "deployment",
        "configuration",
        "unknown",
    ]
    impact_summary: str
    affected_components: list[str]
    urgency_reasoning: str
    immediate_safety_concerns: list[str]
    confidence: float = Field(ge=0, le=1)


class ServiceContext(BaseModel):
    service_name: str
    owner_team: str
    tier: str
    dependencies: list[str]
    runbook_tags: list[str]


class EvidenceItem(BaseModel):
    evidence_id: str
    source_type: Literal[
        "incident",
        "logs",
        "metrics",
        "deployment",
        "runbook",
        "service_catalog",
        "ticket",
        "human",
        "tool_result",
    ]
    source_reference: str
    observed_at: datetime | None
    summary: str
    raw_excerpt: str | None
    reliability: Literal["high", "medium", "low"]
    supports_hypotheses: list[str] = Field(default_factory=list)
    contradicts_hypotheses: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedDocument(BaseModel):
    document_id: str
    chunk_id: str
    title: str
    content: str
    source_uri: str
    relevance_score: float = Field(ge=0, le=1)


class RootCauseHypothesis(BaseModel):
    hypothesis_id: str
    statement: str
    supporting_evidence_ids: list[str]
    contradicting_evidence_ids: list[str]
    missing_evidence: list[str]
    confidence: float = Field(ge=0, le=1)
    rank: int


class DiagnosisResult(BaseModel):
    summary: str
    probable_root_cause: str
    confidence: float = Field(ge=0, le=1)
    primary_hypothesis_id: str
    supporting_evidence_ids: list[str]
    unresolved_questions: list[str]
    customer_impact: str
    technical_impact: str


class RemediationAction(BaseModel):
    action_id: str
    title: str
    description: str
    tool_name: str
    tool_arguments: dict[str, Any]
    action_type: Literal["read", "write"]
    risk_level: Literal["low", "medium", "high", "critical"]
    expected_result: str
    rollback_action: str | None
    verification_queries: list[str]
    dependencies: list[str] = Field(default_factory=list)


class RemediationPlan(BaseModel):
    objective: str
    actions: list[RemediationAction]
    assumptions: list[str]
    risks: list[str]
    success_criteria: list[str]
    rollback_strategy: str
    estimated_duration_minutes: int
    plan_version: str = Field(default_factory=lambda: str(uuid4()))


class RiskAssessment(BaseModel):
    overall_risk: Literal["low", "medium", "high", "critical"]
    contains_write_actions: bool
    prohibited_actions: list[str]
    policy_violations: list[str]
    requires_human_approval: bool
    approval_reason: str
    safe_to_continue: bool


class ApprovalRequest(BaseModel):
    request_id: str
    incident_id: str
    plan: RemediationPlan
    risk_assessment: RiskAssessment
    requested_at: datetime
    expires_at: datetime | None


class ApprovalDecision(BaseModel):
    decision: Literal["approved", "rejected", "edited"]
    decided_by: str
    reason: str
    edited_plan: RemediationPlan | None = None
    decided_at: datetime


class ToolExecutionResult(BaseModel):
    action_id: str
    tool_name: str
    status: Literal["SUCCESS", "FAILED", "SKIPPED"]
    output: dict[str, Any]
    started_at: datetime
    completed_at: datetime
    idempotency_key: str


class VerificationResult(BaseModel):
    status: Literal["RESOLVED", "NOT_RESOLVED", "UNKNOWN"]
    observations: list[str]
    confidence: float = Field(ge=0, le=1)


class GraphError(BaseModel):
    code: str
    message: str
    node: str | None = None
    recoverable: bool = True


class AuditEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    message: str
    actor: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


class IncidentReport(BaseModel):
    incident_id: str
    status: IncidentLifecycleStatus
    severity: str
    executive_summary: str
    probable_root_cause: str
    confidence: float
    supporting_evidence_ids: list[str]
    actions_executed: list[dict[str, Any]]
    verification: VerificationResult | None
    remaining_risks: list[str]
    follow_up_actions: list[str]


class RunResult(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    run_id: str
    thread_id: str
    lifecycle_status: IncidentLifecycleStatus
    final_report: IncidentReport | None = None
    awaiting_approval: ApprovalRequest | None = None


ZERO_COST = Decimal("0")

