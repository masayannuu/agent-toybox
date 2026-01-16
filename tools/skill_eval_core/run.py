from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

from . import checks, extract, prompt as prompt_mod, report as report_mod, suite as suite_mod, utils
from .runner_codex import run_codex
from .validators.registry import Registry, ValidatorContext
from .validators import plantuml as plantuml_validators


def _build_registry() -> Registry:
    reg = Registry()
    plantuml_validators.register(reg)
    return reg


def run_suite(args: argparse.Namespace) -> int:
    script_path = Path(__file__).resolve()
    repo_root = utils.find_repo_root(script_path)

    suite_path = Path(args.suite).resolve()
    suite = suite_mod.load_suite(suite_path)

    skill = args.skill or suite.skill or "plantuml"

    registry = _build_registry()

    now = dt.datetime.now(dt.timezone.utc)
    run_id = now.strftime("%Y-%m-%dT%H%M%SZ")
    run_dir = Path(args.out).resolve() if args.out else repo_root / "eval" / "runs" / f"{run_id}__{suite.suite}"
    try:
        run_dir.relative_to(repo_root)
    except ValueError as e:
        raise RuntimeError(f"--out must be under repo root ({repo_root}): {run_dir}") from e
    run_dir.mkdir(parents=True, exist_ok=True)
    run_dir_rel = run_dir.relative_to(repo_root)

    meta: dict[str, Any] = {
        "run_id": run_id,
        "started_at": now.isoformat(),
        "repo_root": str(repo_root),
        "git_commit": utils.git_commit(repo_root),
        "suite": {
            "name": suite.suite,
            "version": suite.version,
            "path": str(suite_path),
            "sha256": utils.sha256_text(suite_path.read_text(encoding="utf-8")),
        },
        "skill": skill,
        "model": args.model or "default",
        "sandbox": args.sandbox,
        "codex_version": utils.get_codex_version(),
        "extra_config": list(args.config or []),
        "codex_timeout_sec": int(args.codex_timeout_sec),
        "available_validators": registry.names(),
    }
    (run_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    selected_cases = list(suite.cases)
    if args.case:
        wanted = set(args.case)
        selected_cases = [c for c in suite.cases if c.id in wanted]
        missing = wanted - {c.id for c in selected_cases}
        if missing:
            raise ValueError(f"Unknown case ids: {sorted(missing)}")
    if args.max_cases is not None:
        selected_cases = selected_cases[: int(args.max_cases)]

    results: list[dict[str, Any]] = []
    failures = 0

    print(f"Suite: {suite.suite} v{suite.version}")
    print(f"Cases: {len(selected_cases)}")
    print(f"Run dir: {run_dir_rel.as_posix()}")
    print("Tip: open the report after the run:")
    print(f"  - {run_dir_rel.as_posix()}/report.md")
    print("")

    for case in selected_cases:
        idx = len(results) + 1
        print(f"[{idx}/{len(selected_cases)}] {case.id} ({case.diagram_type})")

        case_dir = run_dir / "cases" / case.id
        case_dir.mkdir(parents=True, exist_ok=True)
        case_dir_rel = case_dir.relative_to(repo_root)

        prompt = prompt_mod.build_prompt(
            skill=skill,
            output=suite.output,
            diagram_type=case.diagram_type,
            case_prompt=case.prompt,
        )
        (case_dir / "prompt.txt").write_text(prompt, encoding="utf-8")

        last_message_path = case_dir / "last_message.txt"
        codex_stdout_path = case_dir / "codex.stdout.txt"
        codex_stderr_path = case_dir / "codex.stderr.txt"

        timeout_sec: int | None = None if int(args.codex_timeout_sec) == 0 else int(args.codex_timeout_sec)
        if case.codex_timeout_sec is not None:
            timeout_sec = int(case.codex_timeout_sec)

        codex = run_codex(
            repo_root=repo_root,
            prompt=prompt,
            last_message_path=last_message_path,
            model=args.model,
            sandbox=args.sandbox,
            stdout_path=codex_stdout_path,
            stderr_path=codex_stderr_path,
            extra_config=list(args.config or []),
            timeout_sec=timeout_sec,
        )

        case_result: dict[str, Any] = {
            "id": case.id,
            "diagram_type": case.diagram_type,
            "codex_returncode": codex.returncode,
            "timings": {"codex_sec": codex.elapsed_sec, "codex_timeout_sec": timeout_sec},
            "checks": {"block_only": False, "must_contain": [], "forbid_contain": []},
            "validators": [],
            "artifacts": {},
            "metrics": {},
            "result": "FAIL",
            "notes": "",
        }

        if codex.returncode != 0:
            failures += 1
            if codex.returncode == 124 and timeout_sec is not None:
                case_result["notes"] = f"codex exec timed out ({timeout_sec}s)"
                print(f"  FAIL: {case_result['notes']} (see {case_dir_rel.as_posix()}/codex.stderr.txt)")
                print(
                    f"  Hint: rerun with `--codex-timeout-sec {max(300, timeout_sec * 2)}` "
                    "or set `codex_timeout_sec` for this case in the suite YAML."
                )
            else:
                case_result["notes"] = "codex exec failed"
                print(f"  FAIL: {case_result['notes']} (see {case_dir_rel.as_posix()}/codex.stderr.txt)")
            results.append(case_result)
            continue

        try:
            message = last_message_path.read_text(encoding="utf-8")
            output_text = extract.extract(message, suite.output)
            case_result["checks"]["block_only"] = True
        except Exception as e:
            failures += 1
            case_result["notes"] = f"extract failed: {e}"
            print(f"  FAIL: {case_result['notes']} (see {case_dir_rel.as_posix()}/last_message.txt)")
            results.append(case_result)
            continue

        artifacts_dir = case_dir / "artifacts"
        artifacts_dir.mkdir(parents=True, exist_ok=True)

        out_path = artifacts_dir / f"{case.id}.{suite.output.lang}"
        out_path.write_text(output_text, encoding="utf-8")
        case_result["artifacts"]["output"] = str(out_path.relative_to(repo_root))

        missing_groups = checks.must_contain_failures(output_text, case.must_contain)
        forbid_hit = checks.forbid_contain_hits(output_text, case.forbid_contain)

        case_result["checks"]["must_contain"] = [
            {"s": " OR ".join(group), "ok": not (list(group) in missing_groups)} for group in case.must_contain
        ]
        case_result["checks"]["forbid_contain"] = [{"s": s, "ok": s not in forbid_hit} for s in case.forbid_contain]

        hard_ok = not missing_groups and not forbid_hit
        if not hard_ok:
            notes = ""
            if missing_groups:
                notes += f"missing: {[ ' OR '.join(g) for g in missing_groups ]}. "
            if forbid_hit:
                notes += f"forbidden present: {forbid_hit}. "
            case_result["notes"] = notes

        validators_ok = True
        for name in case.validators:
            v = registry.get(name)
            ctx = ValidatorContext(
                repo_root=repo_root,
                case_id=case.id,
                input_path=out_path,
                artifacts_dir=artifacts_dir,
                meta=meta,
            )
            vres = v.run(ctx)
            case_result["validators"].append(
                {"name": vres.name, "ok": vres.ok, "artifact": vres.artifact, "sec": vres.sec, "notes": vres.notes}
            )
            if vres.artifact:
                case_result["artifacts"][vres.name] = vres.artifact.replace("\\", "/")
            if vres.metrics:
                case_result["metrics"].update(vres.metrics)
            if not vres.ok:
                validators_ok = False

        case_result["metrics"]["lines"] = len([ln for ln in output_text.splitlines() if ln.strip()])

        case_ok = bool(case_result["checks"]["block_only"]) and hard_ok and validators_ok
        case_result["result"] = "PASS" if case_ok else "FAIL"
        if not case_ok:
            failures += 1
            print(f"  FAIL: {case_result['notes'].strip() or 'requirements not satisfied'}")
            print(f"  Artifacts: {case_dir_rel.as_posix()}/artifacts/")
        else:
            artifact_png = case_result["artifacts"].get("plantuml_render_png")
            png_hint = f" png: {artifact_png}" if artifact_png else ""
            print(f"  PASS ({codex.elapsed_sec:.1f}s){png_hint}")

        results.append(case_result)

    report = {
        "meta": meta,
        "results": results,
        "summary": {"total": len(results), "failures": failures, "passes": len(results) - failures},
    }
    (run_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run_dir / "report.md").write_text(report_mod.render_report_md(report), encoding="utf-8")

    report_md = run_dir_rel / "report.md"
    report_json = run_dir_rel / "report.json"

    print("")
    print(f"Report: {report_md.as_posix()}")
    print(f"Report (json): {report_json.as_posix()}")
    print(f"Artifacts: {run_dir_rel.as_posix()}/cases/<case_id>/artifacts/")
    print("")
    print(f"Suite: {suite.suite} v{suite.version}")
    print(f"PASS: {len(results) - failures} / {len(results)}")
    if failures:
        print("FAILURES:")
        for r in results:
            if r["result"] != "PASS":
                print(f"- {r['id']}: {r.get('notes','')}".rstrip())
        return 1
    return 0
