"""Runtime configuration for the incident copilot."""

from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    """Application settings with conservative local defaults."""

    app_name: str = "incident-response-copilot"
    environment: str = os.getenv("APP_ENV", "local")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://incident:incident@localhost:5432/incident_copilot",
    )
    max_investigation_iterations: int = int(os.getenv("MAX_INVESTIGATION_ITERATIONS", "3"))
    max_remediation_attempts: int = int(os.getenv("MAX_REMEDIATION_ATTEMPTS", "2"))
    max_llm_calls: int = int(os.getenv("MAX_LLM_CALLS", "20"))
    max_tool_calls: int = int(os.getenv("MAX_TOOL_CALLS", "30"))
    max_retrieved_runbook_chunks: int = int(os.getenv("MAX_RETRIEVED_RUNBOOK_CHUNKS", "8"))
    approval_ttl_minutes: int = int(os.getenv("APPROVAL_TTL_MINUTES", "30"))


settings = Settings()

