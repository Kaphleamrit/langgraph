# Enterprise Incident Response Copilot

This project implements the PRD workflow as a LangGraph incident-response copilot. It validates an incident, triages it, gathers mock enterprise evidence, retrieves a runbook, ranks hypotheses, produces a diagnosis, creates a remediation plan, pauses for human approval, executes approved mock write tools, verifies the outcome, and emits a final report.

## Quick Start

```powershell
cp .env.example .env
python -m pip install -r requirements.txt
python scripts/run_demo.py --decision approved
python scripts/run_demo.py --decision rejected
```

The demo pauses at a LangGraph interrupt and then resumes with the selected approval decision.

## API

Run the API after installing dependencies:

```powershell
uvicorn incident_copilot.api.app:app --reload
```

Use `Authorization: Bearer demo-token`.

## Commands

```powershell
make setup
make up
make migrate
make seed
make ingest
make demo
make test
make lint
make typecheck
make security
make evaluate
make down
```

## Architecture

The parent graph is defined in `incident_copilot/graph/builder.py`. Nodes are deterministic Python functions or deterministic fake-model calls in `incident_copilot/graph/nodes.py`. Tools are allowlisted in `incident_copilot/tools/registry.py`, and every write action requires human approval before execution.

## Security Warning

All integrations are mock or sandbox adapters. The system never executes shell commands from model output and rejects unknown tools or shell-like tool arguments.

## Troubleshooting

If `fastapi` or `pytest` are missing in the current virtualenv, run `python -m pip install -r requirements.txt`. The graph demo only requires packages already present in the supplied environment.

