CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS incidents (
  incident_id text PRIMARY KEY,
  tenant_id text NOT NULL,
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS runbooks (
  document_id text NOT NULL,
  chunk_id text NOT NULL,
  tenant_id text NOT NULL,
  title text NOT NULL,
  content text NOT NULL,
  embedding vector(3),
  PRIMARY KEY (tenant_id, document_id, chunk_id)
);

CREATE TABLE IF NOT EXISTS approvals (
  request_id text PRIMARY KEY,
  tenant_id text NOT NULL,
  plan_version text NOT NULL,
  decision jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_events (
  event_id text PRIMARY KEY,
  tenant_id text NOT NULL,
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

