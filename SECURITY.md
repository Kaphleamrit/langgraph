# Security Model

The implementation uses allowlisted tools only. Unknown tools, shell-like arguments, and state-changing actions without approval are blocked by policy review.

Tenant isolation is represented at API boundaries and RAG repository boundaries. Production deployments should replace the in-memory repository with PostgreSQL row-level filtering and the PostgreSQL LangGraph checkpointer.

