from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any, Protocol


@dataclasses.dataclass(frozen=True)
class ValidatorContext:
    repo_root: Path
    case_id: str
    input_path: Path
    artifacts_dir: Path
    meta: dict[str, Any]


@dataclasses.dataclass(frozen=True)
class ValidatorResult:
    name: str
    ok: bool
    artifact: str | None
    sec: float
    notes: str = ""
    metrics: dict[str, Any] = dataclasses.field(default_factory=dict)


class Validator(Protocol):
    name: str

    def run(self, ctx: ValidatorContext) -> ValidatorResult: ...


class Registry:
    def __init__(self) -> None:
        self._v: dict[str, Validator] = {}

    def register(self, v: Validator) -> None:
        if v.name in self._v:
            raise ValueError(f"Validator already registered: {v.name}")
        self._v[v.name] = v

    def get(self, name: str) -> Validator:
        v = self._v.get(name)
        if v is None:
            raise ValueError(f"Unknown validator: {name}")
        return v

    def names(self) -> list[str]:
        return sorted(self._v.keys())

