#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

OFFICIAL_DOCKER_IMAGE = "plantuml/plantuml:latest"
LOCAL_DOCKER_IMAGE = "agent-toybox-plantuml:latest"


def _docker_image_exists(image: str) -> bool:
    try:
        res = subprocess.run(
            ["docker", "image", "inspect", image],
            text=True,
            capture_output=True,
            check=False,
        )
        return res.returncode == 0
    except FileNotFoundError:
        return False


def _default_docker_image() -> str:
    env = os.environ.get("PLANTUML_DOCKER_IMAGE")
    if env:
        return env
    if _docker_image_exists(LOCAL_DOCKER_IMAGE):
        return LOCAL_DOCKER_IMAGE
    return OFFICIAL_DOCKER_IMAGE


def _write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _normalize_whitespace(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in normalized.split("\n")]
    return "\n".join(lines).rstrip() + "\n"


def _find_repo_root(start: Path) -> Path:
    for parent in [start, *start.parents]:
        git_dir = parent / ".git"
        if git_dir.exists():
            return parent
    return start.parent


def _ensure_under_repo(repo_root: Path, path: Path) -> Path:
    resolved = path.resolve()
    try:
        return resolved.relative_to(repo_root.resolve())
    except ValueError as e:
        raise RuntimeError(f"Path must be under repo root ({repo_root}): {resolved}") from e


def _docker_cmd(
    repo_root: Path,
    workdir_rel: Path,
    image: str,
    plantuml_args: list[str],
) -> list[str]:
    repo_root = repo_root.resolve()
    workdir_rel = workdir_rel.as_posix().strip("/")
    workdir_in_container = "/work" if workdir_rel in {"", "."} else f"/work/{workdir_rel}"

    cmd = [
        "docker",
        "run",
        "--rm",
        "--user",
        f"{os.getuid()}:{os.getgid()}",
        "-e",
        "HOME=/tmp",
        "-e",
        "JAVA_TOOL_OPTIONS=-Duser.home=/tmp",
        "-v",
        f"{repo_root}:/work",
        "-w",
        workdir_in_container,
        image,
        *plantuml_args,
    ]
    return cmd


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(cmd, text=True, capture_output=True, check=False)
    except FileNotFoundError as e:
        raise RuntimeError(f"Missing command: {cmd[0]}") from e


def cmd_format(args: argparse.Namespace) -> int:
    puml_path = Path(args.puml).resolve()
    original = _read_text(puml_path)
    formatted = _normalize_whitespace(original)

    if args.check:
        if formatted != original.replace("\r\n", "\n").replace("\r", "\n"):
            print(f"Needs formatting: {puml_path}")
            return 1
        print(f"OK: {puml_path}")
        return 0

    if args.out:
        out_path = Path(args.out).resolve()
        _write_text(out_path, formatted)
        print(f"Wrote: {out_path}")
        return 0

    _write_text(puml_path, formatted)
    print(f"Formatted: {puml_path}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    puml_path = Path(args.puml).resolve()
    script_path = Path(__file__).resolve()
    repo_root = _find_repo_root(script_path)

    puml_rel = _ensure_under_repo(repo_root, puml_path)
    workdir_rel = puml_rel.parent
    image = args.docker_image or _default_docker_image()

    cmd = _docker_cmd(
        repo_root=repo_root,
        workdir_rel=workdir_rel,
        image=image,
        plantuml_args=[
            "--check-syntax",
            "--stop-on-error",
            puml_rel.name,
        ],
    )
    res = _run(cmd)
    output = (res.stdout or "") + (res.stderr or "")

    if args.out:
        report_path = Path(args.out).resolve()
        _write_text(report_path, output.strip() + ("\n" if output.strip() else "OK\n"))

    if res.returncode != 0:
        if output:
            sys.stderr.write(output)
            if not output.endswith("\n"):
                sys.stderr.write("\n")
        else:
            sys.stderr.write("Syntax check failed.\n")
        return int(res.returncode or 1)

    print(f"OK: {puml_path}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    puml_path = Path(args.puml).resolve()
    out_path = Path(args.out).resolve()

    if args.validate:
        ok = cmd_validate(
            argparse.Namespace(
                puml=str(puml_path),
                docker_image=args.docker_image,
                out=None,
            )
        )
        if ok != 0:
            return ok

    script_path = Path(__file__).resolve()
    repo_root = _find_repo_root(script_path)

    puml_rel = _ensure_under_repo(repo_root, puml_path)
    out_rel = _ensure_under_repo(repo_root, out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    image = args.docker_image or _default_docker_image()

    expected_name = f"{puml_path.stem}.{args.format}"
    expected_out = out_path.parent / expected_name

    cmd = _docker_cmd(
        repo_root=repo_root,
        workdir_rel=puml_rel.parent,
        image=image,
        plantuml_args=[
            "--format",
            args.format,
            "--output-dir",
            f"/work/{out_rel.parent.as_posix()}",
            "--overwrite",
            puml_rel.name,
        ],
    )
    res = _run(cmd)
    if res.returncode != 0:
        sys.stderr.write((res.stdout or "") + (res.stderr or ""))
        if res.stdout or res.stderr:
            if not (res.stdout or res.stderr).endswith("\n"):
                sys.stderr.write("\n")
        return int(res.returncode or 1)

    if not expected_out.exists():
        return 1

    if expected_out != out_path:
        if out_path.exists():
            out_path.unlink()
        expected_out.replace(out_path)

    print(f"Wrote: {out_path}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    puml_path = Path(args.puml).resolve()

    if not args.no_format:
        fmt_ok = cmd_format(
            argparse.Namespace(
                puml=str(puml_path),
                out=None,
                check=False,
            )
        )
        if fmt_ok != 0:
            return fmt_ok

    validation_out = (
        Path(args.validation_out).resolve()
        if args.validation_out
        else puml_path.with_suffix(".validation.txt")
    )

    ok = cmd_validate(
        argparse.Namespace(
            puml=str(puml_path),
            docker_image=args.docker_image,
            out=str(validation_out),
        )
    )
    if ok != 0:
        return ok

    out_path = Path(args.out).resolve() if args.out else puml_path.with_suffix(f".{args.format}")
    return cmd_render(
        argparse.Namespace(
            puml=str(puml_path),
            docker_image=args.docker_image,
            validate=False,
            format=args.format,
            out=str(out_path),
        )
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Format / validate / render PlantUML locally via official CLI (Docker image by default)."
    )
    parser.set_defaults(func=None)
    parser.add_argument(
        "--docker-image",
        default=None,
        help=(
            f"Docker image to use (priority: --docker-image > env PLANTUML_DOCKER_IMAGE > "
            f"{LOCAL_DOCKER_IMAGE} if built > {OFFICIAL_DOCKER_IMAGE})"
        ),
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    format_parser = subparsers.add_parser("format", help="Format a .puml file (best-effort)")
    format_parser.add_argument("puml", help="Path to .puml file")
    format_parser.add_argument("--out", help="Write formatted output to this file (optional)")
    format_parser.add_argument("--check", action="store_true", help="Check if formatting is needed (no changes)")
    format_parser.set_defaults(func=cmd_format)

    validate_parser = subparsers.add_parser("validate", help="Validate PlantUML syntax (no rendering)")
    validate_parser.add_argument("puml", help="Path to .puml file")
    validate_parser.add_argument("--out", help="Write check output to this file (optional)")
    validate_parser.set_defaults(func=cmd_validate)

    render_parser = subparsers.add_parser("render", help="Render PlantUML to a file")
    render_parser.add_argument("puml", help="Path to .puml file")
    render_parser.add_argument("--format", choices=["png", "svg", "txt"], default="png")
    render_parser.add_argument("--out", required=True, help="Output file path")
    render_parser.add_argument(
        "--no-validate",
        dest="validate",
        action="store_false",
        help="Skip validation step",
    )
    render_parser.set_defaults(validate=True, func=cmd_render)

    build_parser = subparsers.add_parser("build", help="Format, validate, and render (recommended)")
    build_parser.add_argument("puml", help="Path to .puml file")
    build_parser.add_argument("--format", choices=["png", "svg"], default="png")
    build_parser.add_argument("--out", help="Output file path (default: <puml>.<format>)")
    build_parser.add_argument(
        "--validation-out",
        help="Validation output path (default: <puml>.validation.txt)",
    )
    build_parser.add_argument("--no-format", action="store_true", help="Skip formatting step")
    build_parser.set_defaults(func=cmd_build)

    args = parser.parse_args()
    if args.func is None:
        parser.print_help()
        return 2
    try:
        return int(args.func(args))
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
