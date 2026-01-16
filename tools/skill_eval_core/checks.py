from __future__ import annotations

from typing import Iterable


def must_contain_failures(text: str, groups: Iterable[Iterable[str]]) -> list[list[str]]:
    return [list(group) for group in groups if not any(s in text for s in group)]


def forbid_contain_hits(text: str, forbidden: Iterable[str]) -> list[str]:
    return [s for s in forbidden if s in text]

