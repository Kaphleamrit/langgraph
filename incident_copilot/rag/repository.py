"""Tenant-aware in-memory runbook repository used by the local demo."""

from __future__ import annotations

from incident_copilot.models.domain import RetrievedDocument


RUNBOOKS = [
    RetrievedDocument(
        document_id="RUNBOOK-DB-POOL",
        chunk_id="001",
        title="Database Connection Exhaustion",
        content=(
            "Symptoms include high connection-pool utilization, database connection timeouts, "
            "HTTP 500s, and normal database CPU. Recent pool-size configuration changes are a "
            "common cause. Restore the previous pool size, restart application instances after "
            "approval, and monitor error rate, latency, and pool utilization."
        ),
        source_uri="data/runbooks/database-connection-exhaustion.md",
        relevance_score=0.98,
    )
]


class RunbookRepository:
    async def search(self, tenant_id: str, query: str, limit: int = 8) -> list[RetrievedDocument]:
        query_terms = set(query.lower().split())
        ranked = []
        for document in RUNBOOKS:
            text = f"{document.title} {document.content}".lower()
            score = document.relevance_score + sum(0.01 for term in query_terms if term in text)
            ranked.append(document.model_copy(update={"relevance_score": min(score, 1.0)}))
        return sorted(ranked, key=lambda item: item.relevance_score, reverse=True)[:limit]

