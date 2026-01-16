from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def render_report_md(report: dict[str, Any]) -> str:
    meta = report["meta"]
    lines: list[str] = []
    lines.append(f"# Skill Eval Report: {meta['suite']['name']} v{meta['suite']['version']}")
    lines.append("")
    lines.append("## How to view")
    lines.append("- Open artifacts under `cases/<case_id>/artifacts/`.")
    lines.append("- If generation failed, check `cases/<case_id>/codex.stderr.txt` and `cases/<case_id>/last_message.txt`.")
    lines.append("")
    lines.append("## Summary")
    lines.append(f"- total: {report['summary']['total']}")
    lines.append(f"- passes: {report['summary']['passes']}")
    lines.append(f"- failures: {report['summary']['failures']}")
    lines.append("")
    lines.append("## Run metadata")
    lines.append(f"- run_id: {meta['run_id']}")
    lines.append(f"- commit: {meta['git_commit']}")
    lines.append(f"- model: {meta['model']}")
    lines.append(f"- sandbox: {meta['sandbox']}")
    if "codex_timeout_sec" in meta:
        lines.append(f"- codex_timeout_sec: {meta['codex_timeout_sec']}")
    lines.append("")
    lines.append("| case_id | result | validators | notes |")
    lines.append("|---|---:|---|---|")
    for r in report["results"]:
        validators = ", ".join([v["name"] for v in r.get("validators", [])])
        notes = (r.get("notes") or "").replace("\n", " ").strip()
        lines.append(f"| {r['id']} | {r['result']} | {validators} | {notes} |")
    lines.append("")
    lines.append("## Case details")
    for r in report["results"]:
        lines.append(f"### {r['id']} ({r['diagram_type']}) — {r['result']}")
        lines.append("")
        timings = r.get("timings") or {}
        codex_sec = timings.get("codex_sec")
        codex_timeout_sec = timings.get("codex_timeout_sec")
        if isinstance(codex_sec, (int, float)):
            lines.append(f"- codex_sec: {codex_sec:.2f}")
        if isinstance(codex_timeout_sec, int):
            lines.append(f"- codex_timeout_sec: {codex_timeout_sec}")
        lines.append(f"- output: {r.get('artifacts', {}).get('output', '')}")
        for v in r.get("validators", []):
            name = v.get("name")
            artifact = v.get("artifact")
            sec = v.get("sec")
            if name and artifact:
                if isinstance(sec, (int, float)):
                    lines.append(f"- {name}: {artifact} ({sec:.2f}s)")
                else:
                    lines.append(f"- {name}: {artifact}")
        metrics = r.get("metrics") or {}
        if metrics:
            lines.append(f"- metrics: {json.dumps(metrics, ensure_ascii=False)}")
        if r.get("notes"):
            lines.append(f"- notes: {r['notes'].strip()}")
        lines.append("")

    lines.append("## Inputs")
    lines.append(f"- suite: {Path(meta['suite']['path']).as_posix()}")
    lines.append(f"- repo_root: {Path(meta['repo_root']).as_posix()}")
    return "\n".join(lines) + "\n"

