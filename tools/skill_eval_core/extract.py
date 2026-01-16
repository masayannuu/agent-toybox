from __future__ import annotations

import dataclasses
import re

from .suite import OutputSpec


@dataclasses.dataclass(frozen=True)
class ExtractResult:
    text: str
    ok: bool
    error: str | None = None


def extract(text: str, spec: OutputSpec) -> str:
    if spec.type != "fenced_codeblock":
        raise ValueError(f"Unsupported output.type: {spec.type}")
    return _extract_single_fenced_codeblock(text, spec)


def _extract_single_fenced_codeblock(text: str, spec: OutputSpec) -> str:
    fence_re = re.compile(r"```(?P<lang>[^\n`]*)\n(?P<body>.*?)\n```", re.DOTALL)
    matches = list(fence_re.finditer(text.strip()))
    if not matches:
        raise ValueError("No fenced code block found in model output")

    candidates: list[tuple[str, str]] = []
    # (full_match, body)
    for m in matches:
        lang = (m.group("lang") or "").strip().lower()
        body = m.group("body")

        lang_ok = bool(lang) and (lang in set(spec.accept_langs))
        unlabeled_ok = spec.allow_unlabeled and (not lang) and all(req in body for req in spec.require_contains)
        if lang_ok or unlabeled_ok:
            candidates.append((m.group(0), body))

    if len(candidates) != 1:
        raise ValueError(f"Expected exactly one matching code block, found {len(candidates)}")

    full_block, body = candidates[0]

    if spec.block_only and text.strip() != full_block.strip():
        raise ValueError("Output must contain only the code block (no extra text)")

    normalized = body.replace("\r\n", "\n").replace("\r", "\n").rstrip() + "\n"
    missing = [req for req in spec.require_contains if req and (req not in normalized)]
    if missing:
        raise ValueError(f"Output missing required substrings: {missing}")

    return normalized

