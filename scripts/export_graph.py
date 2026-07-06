"""Export the graph Mermaid diagram."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from incident_copilot.graph.builder import graph


def main() -> None:
    output = Path("docs/architecture/incident_graph.md")
    mermaid = graph.get_graph().draw_mermaid()
    output.write_text(f"# Incident Graph\n\n```mermaid\n{mermaid}\n```\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
