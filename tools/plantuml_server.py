#!/usr/bin/env python3
from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    candidates = [
        repo_root / "skills/plantuml/scripts/plantuml_server.py",
        repo_root / ".codex/skills/plantuml/scripts/plantuml_server.py",
    ]
    skill_script = next((p for p in candidates if p.exists()), None)

    if skill_script is None:
        print("Error: missing PlantUML skill tool (searched):", file=sys.stderr)
        for p in candidates:
            print(f"- {p}", file=sys.stderr)
        return 1

    runpy.run_path(str(skill_script), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
