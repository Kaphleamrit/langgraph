"""LangGraph builder for the parent incident response workflow."""

from __future__ import annotations

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph

from incident_copilot.graph import nodes
from incident_copilot.graph.routing import (
    route_after_approval,
    route_after_evidence,
    route_after_policy,
    route_after_verification,
)
from incident_copilot.graph.state import IncidentGraphState


def build_graph(checkpointer: InMemorySaver | None = None):
    workflow = StateGraph(IncidentGraphState)
    workflow.add_node("validate_incident", nodes.validate_incident)
    workflow.add_node("initialize_context", nodes.initialize_context)
    workflow.add_node("triage_subgraph", nodes.triage_subgraph)
    workflow.add_node("gather_evidence", nodes.gather_evidence)
    workflow.add_node("retrieve_runbooks", nodes.retrieve_runbooks)
    workflow.add_node("evidence_join", nodes.evidence_join)
    workflow.add_node("generate_hypotheses", nodes.generate_hypotheses)
    workflow.add_node("gather_additional_evidence", nodes.gather_additional_evidence)
    workflow.add_node("produce_diagnosis", nodes.produce_diagnosis)
    workflow.add_node("create_remediation_plan", nodes.create_remediation_plan)
    workflow.add_node("policy_and_risk_review", nodes.policy_and_risk_review)
    workflow.add_node("human_approval", nodes.human_approval)
    workflow.add_node("validate_edited_plan", nodes.validate_edited_plan)
    workflow.add_node("handle_rejection", nodes.handle_rejection)
    workflow.add_node("execute_read_only_steps", nodes.execute_read_only_steps)
    workflow.add_node("execute_remediation", nodes.execute_remediation)
    workflow.add_node("verify_outcome", nodes.verify_outcome)
    workflow.add_node("escalate", nodes.escalate)
    workflow.add_node("final_report", nodes.final_report)

    workflow.add_edge(START, "validate_incident")
    workflow.add_edge("validate_incident", "initialize_context")
    workflow.add_edge("initialize_context", "triage_subgraph")
    workflow.add_edge("triage_subgraph", "gather_evidence")
    workflow.add_edge("gather_evidence", "retrieve_runbooks")
    workflow.add_edge("retrieve_runbooks", "evidence_join")
    workflow.add_edge("evidence_join", "generate_hypotheses")
    workflow.add_conditional_edges(
        "generate_hypotheses",
        route_after_evidence,
        {
            "gather_additional_evidence": "gather_additional_evidence",
            "produce_diagnosis": "produce_diagnosis",
            "escalate": "escalate",
        },
    )
    workflow.add_edge("gather_additional_evidence", "generate_hypotheses")
    workflow.add_edge("produce_diagnosis", "create_remediation_plan")
    workflow.add_edge("create_remediation_plan", "policy_and_risk_review")
    workflow.add_conditional_edges(
        "policy_and_risk_review",
        route_after_policy,
        {
            "escalate": "escalate",
            "execute_read_only_steps": "execute_read_only_steps",
            "human_approval": "human_approval",
        },
    )
    workflow.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "execute_remediation": "execute_remediation",
            "validate_edited_plan": "validate_edited_plan",
            "handle_rejection": "handle_rejection",
        },
    )
    workflow.add_edge("validate_edited_plan", "policy_and_risk_review")
    workflow.add_edge("handle_rejection", "final_report")
    workflow.add_edge("execute_read_only_steps", "verify_outcome")
    workflow.add_edge("execute_remediation", "verify_outcome")
    workflow.add_conditional_edges(
        "verify_outcome",
        route_after_verification,
        {
            "final_report": "final_report",
            "gather_additional_evidence": "gather_additional_evidence",
            "escalate": "escalate",
        },
    )
    workflow.add_edge("escalate", "final_report")
    workflow.add_edge("final_report", END)
    serializer = JsonPlusSerializer(
        allowed_msgpack_modules=[
            ("incident_copilot.models.domain", "ApprovalDecision"),
            ("incident_copilot.models.domain", "ApprovalRequest"),
            ("incident_copilot.models.domain", "AuditEvent"),
            ("incident_copilot.models.domain", "DiagnosisResult"),
            ("incident_copilot.models.domain", "EvidenceItem"),
            ("incident_copilot.models.domain", "GraphError"),
            ("incident_copilot.models.domain", "IncidentInput"),
            ("incident_copilot.models.domain", "IncidentLifecycleStatus"),
            ("incident_copilot.models.domain", "IncidentReport"),
            ("incident_copilot.models.domain", "NormalizedIncident"),
            ("incident_copilot.models.domain", "RemediationAction"),
            ("incident_copilot.models.domain", "RemediationPlan"),
            ("incident_copilot.models.domain", "RetrievedDocument"),
            ("incident_copilot.models.domain", "RiskAssessment"),
            ("incident_copilot.models.domain", "RootCauseHypothesis"),
            ("incident_copilot.models.domain", "ServiceContext"),
            ("incident_copilot.models.domain", "TokenUsage"),
            ("incident_copilot.models.domain", "ToolExecutionResult"),
            ("incident_copilot.models.domain", "TriageResult"),
            ("incident_copilot.models.domain", "VerificationResult"),
        ]
    )
    return workflow.compile(checkpointer=checkpointer or InMemorySaver(serde=serializer))


graph = build_graph()
