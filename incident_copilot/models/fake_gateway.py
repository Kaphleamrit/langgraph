"""Deterministic model gateway for tests and local demos."""

from __future__ import annotations

from incident_copilot.models.domain import (
    DiagnosisResult,
    EvidenceItem,
    RemediationAction,
    RemediationPlan,
    RootCauseHypothesis,
    TriageResult,
)


class FakeModelGateway:
    """A deterministic stand-in for structured LLM responses."""

    async def triage(self, title: str, description: str, service_name: str) -> TriageResult:
        text = f"{title} {description}".lower()
        severity = "SEV2" if any(term in text for term in ["checkout", "500", "outage"]) else "SEV3"
        category = "availability" if any(term in text for term in ["500", "failure", "checkout"]) else "unknown"
        return TriageResult(
            severity=severity,
            category=category,
            impact_summary=f"{service_name} is affecting customer checkout availability.",
            affected_components=[service_name, "postgres"],
            urgency_reasoning="Customer-visible failures and latency require rapid mitigation.",
            immediate_safety_concerns=["Avoid unapproved production write actions."],
            confidence=0.92,
        )

    async def hypotheses(self, evidence: list[EvidenceItem]) -> list[RootCauseHypothesis]:
        evidence_ids = [item.evidence_id for item in evidence]
        return [
            RootCauseHypothesis(
                hypothesis_id="HYP-001",
                statement="Database connection-pool exhaustion caused by a recent configuration regression.",
                supporting_evidence_ids=[item.evidence_id for item in evidence if item.source_type in {"logs", "metrics", "deployment", "runbook"}],
                contradicting_evidence_ids=[],
                missing_evidence=[],
                confidence=0.93,
                rank=1,
            ),
            RootCauseHypothesis(
                hypothesis_id="HYP-002",
                statement="The primary database is saturated.",
                supporting_evidence_ids=[item for item in evidence_ids if "METRIC" in item],
                contradicting_evidence_ids=[item for item in evidence_ids if "DBCPU" in item],
                missing_evidence=["Database wait event details"],
                confidence=0.34,
                rank=2,
            ),
        ]

    async def diagnosis(
        self,
        hypotheses: list[RootCauseHypothesis],
        evidence: list[EvidenceItem],
        customer_impact: str | None,
    ) -> DiagnosisResult:
        primary = sorted(hypotheses, key=lambda item: item.rank)[0]
        return DiagnosisResult(
            summary="Checkout failures increased after a payments-api configuration deployment.",
            probable_root_cause=primary.statement,
            confidence=primary.confidence,
            primary_hypothesis_id=primary.hypothesis_id,
            supporting_evidence_ids=primary.supporting_evidence_ids,
            unresolved_questions=[],
            customer_impact=customer_impact or "Customers experienced checkout failures.",
            technical_impact="HTTP 500s, high latency, and database connection timeouts.",
        )

    async def remediation_plan(self) -> RemediationPlan:
        return RemediationPlan(
            objective="Restore payments-api database connectivity by reverting the unsafe pool-size change.",
            actions=[
                RemediationAction(
                    action_id="ACTION-001",
                    title="Restore the previous connection-pool configuration",
                    description="Set payments-api DB_POOL_SIZE back to the last known safe value.",
                    tool_name="mock.update_config",
                    tool_arguments={"service_name": "payments-api", "key": "DB_POOL_SIZE", "value": "40"},
                    action_type="write",
                    risk_level="medium",
                    expected_result="New instances use the safe connection pool size.",
                    rollback_action="Set DB_POOL_SIZE back to the prior deployed value.",
                    verification_queries=["pool utilization", "connection timeout count"],
                ),
                RemediationAction(
                    action_id="ACTION-002",
                    title="Restart affected payments-api instances",
                    description="Restart sandbox payments-api instances so the restored configuration takes effect.",
                    tool_name="mock.restart_service",
                    tool_arguments={"service_name": "payments-api", "environment": "production"},
                    action_type="write",
                    risk_level="medium",
                    expected_result="Instances reload the restored configuration.",
                    rollback_action="Revert the configuration and restart again if needed.",
                    verification_queries=["http 500 rate", "p95 latency", "pool utilization"],
                    dependencies=["ACTION-001"],
                ),
            ],
            assumptions=["The latest deployment changed only application configuration."],
            risks=["Restarting instances can briefly reduce capacity."],
            success_criteria=[
                "HTTP 500 rate below 1%.",
                "P95 latency below 500 ms.",
                "Connection-pool utilization below 70%.",
            ],
            rollback_strategy="Revert the configuration change and escalate to the database team if metrics worsen.",
            estimated_duration_minutes=10,
        )

