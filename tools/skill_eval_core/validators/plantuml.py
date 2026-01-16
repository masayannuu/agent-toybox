from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .registry import Validator, ValidatorContext, ValidatorResult


def _png_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    ihdr = data.find(b"IHDR")
    if ihdr == -1:
        return None
    start = ihdr + 4
    if len(data) < start + 8:
        return None
    width = int.from_bytes(data[start : start + 4], "big")
    height = int.from_bytes(data[start + 4 : start + 8], "big")
    return width, height


class PlantUmlValidate(Validator):
    name = "plantuml_validate"

    def run(self, ctx: ValidatorContext) -> ValidatorResult:
        started = time.time()
        out = ctx.artifacts_dir / f"{ctx.input_path.stem}.validation.txt"
        res = subprocess.run(
            [
                sys.executable,
                "tools/plantuml_server.py",
                "validate",
                str(ctx.input_path),
                "--out",
                str(out),
            ],
            cwd=str(ctx.repo_root),
            text=True,
            capture_output=True,
            check=False,
        )
        ok = res.returncode == 0
        artifact = str(out.relative_to(ctx.repo_root).as_posix())
        return ValidatorResult(name=self.name, ok=ok, artifact=artifact, sec=float(time.time() - started))


class PlantUmlRenderPng(Validator):
    name = "plantuml_render_png"

    def run(self, ctx: ValidatorContext) -> ValidatorResult:
        started = time.time()
        out = ctx.artifacts_dir / f"{ctx.input_path.stem}.png"
        res = subprocess.run(
            [
                sys.executable,
                "tools/plantuml_server.py",
                "render",
                str(ctx.input_path),
                "--format",
                "png",
                "--out",
                str(out),
            ],
            cwd=str(ctx.repo_root),
            text=True,
            capture_output=True,
            check=False,
        )
        ok = res.returncode == 0
        artifact = str(out.relative_to(ctx.repo_root).as_posix())

        metrics: dict[str, Any] = {}
        dims = _png_dimensions(out)
        if dims:
            metrics["png_width"] = dims[0]
            metrics["png_height"] = dims[1]

        return ValidatorResult(
            name=self.name,
            ok=ok,
            artifact=artifact,
            sec=float(time.time() - started),
            metrics=metrics,
        )


def register(registry: Any) -> None:
    registry.register(PlantUmlValidate())
    registry.register(PlantUmlRenderPng())

