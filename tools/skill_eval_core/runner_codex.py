from __future__ import annotations

import dataclasses
import os
import subprocess
import sys
import time
from pathlib import Path


@dataclasses.dataclass(frozen=True)
class CodexRunResult:
    returncode: int
    elapsed_sec: float
    timeout_sec: int | None


def run_codex(
    *,
    repo_root: Path,
    prompt: str,
    last_message_path: Path,
    model: str | None,
    sandbox: str,
    stdout_path: Path,
    stderr_path: Path,
    extra_config: list[str],
    timeout_sec: int | None,
) -> CodexRunResult:
    cmd: list[str] = [
        "codex",
        "exec",
        "--cd",
        str(repo_root),
        "--sandbox",
        sandbox,
        "--output-last-message",
        str(last_message_path),
    ]
    if model:
        cmd += ["--model", model]
    for item in extra_config:
        cmd += ["--config", item]
    cmd += ["-"]

    started = time.time()
    timed_out = False

    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stderr_path.parent.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    prompt_bytes = prompt.encode("utf-8")

    try:
        with stdout_path.open("wb") as stdout_f, stderr_path.open("wb") as stderr_f:
            proc = subprocess.Popen(
                cmd,
                cwd=str(repo_root),
                stdin=subprocess.PIPE,
                stdout=stdout_f,
                stderr=stderr_f,
                env=env,
            )
            assert proc.stdin is not None
            proc.stdin.write(prompt_bytes)
            proc.stdin.close()

            spinner = "|/-\\"
            spinner_idx = 0
            last_tick = time.time()
            while proc.poll() is None:
                if timeout_sec is not None and (time.time() - started) >= timeout_sec:
                    timed_out = True
                    proc.kill()
                    break

                if sys.stdout.isatty() and (time.time() - last_tick) >= 1.0:
                    elapsed = time.time() - started
                    sys.stdout.write(f"\r    generating… {spinner[spinner_idx % len(spinner)]} {elapsed:5.1f}s")
                    sys.stdout.flush()
                    spinner_idx += 1
                    last_tick = time.time()

                time.sleep(0.05)

            rc = 124 if timed_out else int(proc.wait())
    except FileNotFoundError as e:
        raise RuntimeError(f"Missing command: {cmd[0]}") from e
    finally:
        elapsed = time.time() - started
        if sys.stdout.isatty():
            sys.stdout.write("\r" + (" " * 80) + "\r")
            sys.stdout.flush()

    return CodexRunResult(returncode=int(rc), elapsed_sec=float(elapsed), timeout_sec=timeout_sec)
