#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path


def _bootstrap_repo_root() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(repo_root))


def main(argv: list[str] | None = None) -> int:
    _bootstrap_repo_root()
    try:
        from tools.skill_eval_core.cli import main as core_main

        return int(core_main(argv))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

