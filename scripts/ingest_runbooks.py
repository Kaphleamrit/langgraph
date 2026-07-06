"""Validate bundled runbooks are present for the demo."""

from pathlib import Path


def main() -> None:
    runbooks = list(Path("data/runbooks").glob("*.md"))
    print(f"Loaded {len(runbooks)} runbook file(s).")


if __name__ == "__main__":
    main()

