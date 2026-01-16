from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


def find_repo_root(start: Path) -> Path:
    for parent in [start, *start.parents]:
        if (parent / ".git").exists():
            return parent
    return start.parent


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_commit(repo_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            text=True,
            capture_output=True,
            check=False,
        )
        if res.returncode == 0:
            return (res.stdout or "").strip()
    except FileNotFoundError:
        pass
    return "unknown"


def get_codex_version() -> str:
    try:
        res = subprocess.run(["codex", "--version"], text=True, capture_output=True, check=False)
        if res.returncode == 0:
            return (res.stdout or "").strip()
    except FileNotFoundError:
        pass
    return "unknown"

