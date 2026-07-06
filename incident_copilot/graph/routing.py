"""Typed routing functions for the incident graph."""

from __future__ import annotations

from typing import Literal

from incident_copilot.config import settings
from incident_copilot.graph.state import IncidentGraphState

EvidenceRoute = Literal["gather_additional_evidence", "produce_diagnosis", "escalate"]
RiskRoute = Literal["escalate", "execute_read_only_steps", "human_approval"]
ApprovalRoute = Literal["execute_remediation", "validate_edited_plan", "handle_rejection"]
VerificationRoute = Literal["final_report", "gather_additional_evidence", "escalate"]


def route_after_evidence(state: IncidentGraphState) -> EvidenceRoute:
    if state.get("llm_call_count", 0) >= settings.max_llm_calls:
        return "escalate"
    hypotheses = state.get("hypotheses", [])
    if not hypotheses:
        return "gather_additional_evidence"
    best = max(hypotheses, key=lambda item: item.confidence)
    if best.confidence >= 0.7:
        return "produce_diagnosis"
    if state.get("investigation_iteration", 0) >= settings.max_investigation_iterations:
        return "escalate"
    return "gather_additional_evidence"


def route_after_policy(state: IncidentGraphState) -> RiskRoute:
    assessment = state["risk_assessment"]
    if not assessment.safe_to_continue:
        return "escalate"
    if assessment.requires_human_approval:
        return "human_approval"
    return "execute_read_only_steps"


def route_after_approval(state: IncidentGraphState) -> ApprovalRoute:
    decision = state["approval_decision"]
    if decision.decision == "approved":
        return "execute_remediation"
    if decision.decision == "edited":
        return "validate_edited_plan"
    return "handle_rejection"


def route_after_verification(state: IncidentGraphState) -> VerificationRoute:
    verification = state["verification_result"]
    if verification.status == "RESOLVED":
        return "final_report"
    if state.get("remediation_attempt", 0) >= settings.max_remediation_attempts:
        return "escalate"
    if state.get("investigation_iteration", 0) >= settings.max_investigation_iterations:
        return "escalate"
    return "gather_additional_evidence"

