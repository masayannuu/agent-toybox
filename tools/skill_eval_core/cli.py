from __future__ import annotations

import argparse

from .run import run_suite


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate agent skills with hard checks + pluggable validators.")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run a suite and write a report")
    run.add_argument("--suite", required=True, help="Path to suite YAML (eval/suites/...)")
    run.add_argument("--out", help="Output directory (default: eval/runs/<run_id>__<suite>)")
    run.add_argument("--skill", help="Skill name to reference in prompts (default: suite.skill or plantuml)")
    run.add_argument("--model", help="Codex model name (default: CLI default)")
    run.add_argument(
        "--sandbox",
        default="read-only",
        choices=["read-only", "workspace-write", "danger-full-access"],
        help="Codex sandbox mode for generation (default: read-only)",
    )
    run.add_argument(
        "-c",
        "--config",
        action="append",
        help="Pass through config override to `codex exec` (repeatable), e.g. -c model=\"gpt-5.2\"",
    )
    run.add_argument(
        "--codex-timeout-sec",
        type=int,
        default=180,
        help="Timeout per `codex exec` call in seconds (default: 180; set 0 to disable)",
    )
    run.add_argument("--case", action="append", help="Run only the specified case id (repeatable)")
    run.add_argument("--max-cases", type=int, help="Run only first N cases")
    run.set_defaults(func=run_suite)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))

