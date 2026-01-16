from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any


@dataclasses.dataclass(frozen=True)
class OutputSpec:
    """
    Declarative output extraction rules.

    Current supported types:
    - fenced_codeblock
    """

    type: str = "fenced_codeblock"
    lang: str = "puml"
    accept_langs: tuple[str, ...] = ("puml", "plantuml")
    allow_unlabeled: bool = True
    block_only: bool = True
    require_contains: tuple[str, ...] = ("@startuml", "@enduml")


@dataclasses.dataclass(frozen=True)
class CaseSpec:
    id: str
    diagram_type: str
    prompt: str
    must_contain: tuple[tuple[str, ...], ...]
    forbid_contain: tuple[str, ...]
    validators: tuple[str, ...]
    codex_timeout_sec: int | None = None


@dataclasses.dataclass(frozen=True)
class SuiteSpec:
    suite: str
    version: int
    skill: str | None
    output: OutputSpec
    cases: tuple[CaseSpec, ...]


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "PyYAML is required. Run via `uv run --with pyyaml python tools/skill_eval.py ...`"
        ) from e

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid suite YAML (expected mapping): {path}")
    return data


def _parse_output_spec(raw: object | None, suite_path: Path) -> OutputSpec:
    if raw is None:
        return OutputSpec()
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid output spec (expected mapping): {suite_path}")

    typ = raw.get("type", "fenced_codeblock")
    if typ != "fenced_codeblock":
        raise ValueError(f"Unsupported output.type: {typ} in {suite_path}")

    lang = raw.get("lang", "puml")
    if not isinstance(lang, str) or not lang.strip():
        raise ValueError(f"Invalid output.lang in {suite_path}")

    accept_langs_raw = raw.get("accept_langs", ("puml", "plantuml"))
    if isinstance(accept_langs_raw, str):
        accept_langs = (accept_langs_raw.strip().lower(),)
    elif isinstance(accept_langs_raw, list) and all(isinstance(x, str) and x.strip() for x in accept_langs_raw):
        accept_langs = tuple([x.strip().lower() for x in accept_langs_raw])
    elif isinstance(accept_langs_raw, tuple) and all(isinstance(x, str) and x.strip() for x in accept_langs_raw):
        accept_langs = tuple([x.strip().lower() for x in accept_langs_raw])
    else:
        raise ValueError(f"Invalid output.accept_langs in {suite_path}")

    allow_unlabeled = raw.get("allow_unlabeled", True)
    block_only = raw.get("block_only", True)
    if not isinstance(allow_unlabeled, bool):
        raise ValueError(f"Invalid output.allow_unlabeled in {suite_path}")
    if not isinstance(block_only, bool):
        raise ValueError(f"Invalid output.block_only in {suite_path}")

    require_contains_raw = raw.get("require_contains", ("@startuml", "@enduml"))
    if isinstance(require_contains_raw, str):
        require_contains = (require_contains_raw,)
    elif isinstance(require_contains_raw, list) and all(isinstance(x, str) for x in require_contains_raw):
        require_contains = tuple(require_contains_raw)
    elif isinstance(require_contains_raw, tuple) and all(isinstance(x, str) for x in require_contains_raw):
        require_contains = tuple(require_contains_raw)
    else:
        raise ValueError(f"Invalid output.require_contains in {suite_path}")

    return OutputSpec(
        type="fenced_codeblock",
        lang=lang.strip().lower(),
        accept_langs=accept_langs,
        allow_unlabeled=allow_unlabeled,
        block_only=block_only,
        require_contains=require_contains,
    )


def parse_suite(data: dict[str, Any], suite_path: Path) -> SuiteSpec:
    suite = data.get("suite")
    version = data.get("version")
    cases_raw = data.get("cases")

    if not isinstance(suite, str) or not suite.strip():
        raise ValueError(f"Missing/invalid `suite` in {suite_path}")
    if not isinstance(version, int):
        raise ValueError(f"Missing/invalid `version` in {suite_path}")
    if not isinstance(cases_raw, list) or not cases_raw:
        raise ValueError(f"Missing/invalid `cases` in {suite_path}")

    skill = data.get("skill", None)
    if skill is not None and (not isinstance(skill, str) or not skill.strip()):
        raise ValueError(f"Invalid `skill` in {suite_path}")

    output = _parse_output_spec(data.get("output"), suite_path)

    cases: list[CaseSpec] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(cases_raw):
        if not isinstance(raw, dict):
            raise ValueError(f"Invalid case at index {idx} in {suite_path}")

        case_id = raw.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"Missing/invalid case id at index {idx} in {suite_path}")
        if case_id in seen_ids:
            raise ValueError(f"Duplicate case id: {case_id} in {suite_path}")
        seen_ids.add(case_id)

        diagram_type = raw.get("diagram_type", "unknown")
        prompt = raw.get("prompt", "")
        must_contain_raw = raw.get("must_contain", []) or []
        forbid_contain = raw.get("forbid_contain", []) or []
        validators = raw.get("validators", []) or []
        codex_timeout_sec = raw.get("codex_timeout_sec", None)

        if not isinstance(diagram_type, str):
            raise ValueError(f"Invalid diagram_type for case {case_id} in {suite_path}")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(f"Missing/invalid prompt for case {case_id} in {suite_path}")

        must_contain: list[tuple[str, ...]] = []
        if not isinstance(must_contain_raw, list):
            raise ValueError(f"Invalid must_contain for case {case_id} in {suite_path}")
        for item in must_contain_raw:
            if isinstance(item, str):
                must_contain.append((item,))
                continue
            if isinstance(item, list) and item and all(isinstance(x, str) for x in item):
                must_contain.append(tuple(item))
                continue
            raise ValueError(f"Invalid must_contain entry for case {case_id} in {suite_path}: {item!r}")

        if not isinstance(forbid_contain, list) or any(not isinstance(x, str) for x in forbid_contain):
            raise ValueError(f"Invalid forbid_contain for case {case_id} in {suite_path}")
        if not isinstance(validators, list) or any(not isinstance(x, str) for x in validators):
            raise ValueError(f"Invalid validators for case {case_id} in {suite_path}")

        if codex_timeout_sec is not None:
            if not isinstance(codex_timeout_sec, int) or codex_timeout_sec < 0:
                raise ValueError(f"Invalid codex_timeout_sec for case {case_id} in {suite_path}")
            if codex_timeout_sec == 0:
                codex_timeout_sec = None

        cases.append(
            CaseSpec(
                id=case_id,
                diagram_type=diagram_type,
                prompt=prompt,
                must_contain=tuple(must_contain),
                forbid_contain=tuple(forbid_contain),
                validators=tuple(validators),
                codex_timeout_sec=codex_timeout_sec,
            )
        )

    return SuiteSpec(suite=suite, version=version, skill=skill.strip() if isinstance(skill, str) else None, output=output, cases=tuple(cases))


def load_suite(path: Path) -> SuiteSpec:
    data = _load_yaml(path)
    return parse_suite(data, suite_path=path)

