#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _skills_root() -> Path:
    return _repo_root() / "skills"


def _discover_skills(skills_root: Path) -> list[str]:
    if not skills_root.exists():
        return []
    skills: list[str] = []
    for child in sorted(skills_root.iterdir()):
        if not child.is_dir():
            continue
        if child.name.startswith("."):
            continue
        if (child / "SKILL.md").exists():
            skills.append(child.name)
    return skills


def _dest_root(target_repo: Path, platform: str) -> Path:
    if platform == "codex":
        return target_repo / ".codex" / "skills"
    if platform == "claude":
        return target_repo / ".claude" / "skills"
    raise ValueError(f"Unknown platform: {platform}")


def cmd_list(_: argparse.Namespace) -> int:
    skills = _discover_skills(_skills_root())
    for name in skills:
        print(name)
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    skills_root = _skills_root()
    available = set(_discover_skills(skills_root))

    target_repo = Path(args.target).expanduser().resolve()
    if not target_repo.exists():
        print(f"Error: target does not exist: {target_repo}", file=sys.stderr)
        return 2
    if not target_repo.is_dir():
        print(f"Error: target is not a directory: {target_repo}", file=sys.stderr)
        return 2

    requested = list(args.skill or [])
    if not requested:
        requested = sorted(available)

    unknown = sorted(set(requested) - available)
    if unknown:
        print(f"Error: unknown skill(s): {unknown}", file=sys.stderr)
        print("Available skills:", file=sys.stderr)
        for name in sorted(available):
            print(f"- {name}", file=sys.stderr)
        return 2

    dest_root = _dest_root(target_repo, args.platform)
    dest_root.mkdir(parents=True, exist_ok=True)

    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".tmp", ".packages", "plantuml.com")

    for name in requested:
        src = skills_root / name
        dst = dest_root / name
        if dst.exists():
            if not args.overwrite:
                print(f"Error: already exists (use --overwrite): {dst}", file=sys.stderr)
                return 2
            shutil.rmtree(dst)
        shutil.copytree(src, dst, symlinks=False, ignore=ignore)
        print(f"Installed: {dst}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Copy skills/ into another repo for Codex (.codex/skills) or Claude (.claude/skills)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser("list", help="List available skills in this repo")
    list_cmd.set_defaults(func=cmd_list)

    install = sub.add_parser("install", help="Install skills into a target repo")
    install.add_argument("--platform", choices=["codex", "claude"], required=True)
    install.add_argument("--target", required=True, help="Path to the target repository")
    install.add_argument("--skill", action="append", help="Skill name to install (repeatable; default: all)")
    install.add_argument("--overwrite", action="store_true", help="Overwrite existing installed skills")
    install.set_defaults(func=cmd_install)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
