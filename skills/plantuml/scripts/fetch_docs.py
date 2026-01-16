#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import sys
import urllib.error
import urllib.request
from pathlib import Path


DEFAULT_PAGES: list[str] = [
    "index",
    "starting",
    "running",
    "command-line",
    "preprocessing",
    "stdlib",
    "theme",
    "style",
    "skinparam",
    "font",
    "unicode",
    "security",
    "faq",
    "faq-install",
    "changes",
    "guide",
    "sequence-diagram",
    "activity-diagram-beta",
    "class-diagram",
    "state-diagram",
    "use-case-diagram",
    "component-diagram",
    "object-diagram",
    "deployment-diagram",
    "timing-diagram",
    "mindmap-diagram",
    "gantt-diagram",
    "wbs-diagram",
    "nwdiag",
    "salt",
    "er-diagram",
    "archimate-diagram",
]


def _skill_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def _fetch_markdown(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "agent-toybox-docs-fetch/1.0",
            "Accept": "text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def _extract_title(md: str, fallback: str) -> str:
    for line in md.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or fallback
    return fallback


def _write_doc(*, out_path: Path, title: str, source_url: str, fetched_at: str, body: str) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    safe_title = title.replace('"', '\\"')
    content = (
        "---\n"
        f'title: "{safe_title}"\n'
        f'source_url: "{source_url}"\n'
        f'fetched_at: "{fetched_at}"\n'
        "---\n\n"
        f"{body.rstrip()}\n"
    )
    out_path.write_text(content, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Fetch PlantUML official docs into a local cache for offline search.\n"
            "Note: uses alphadoc over HTTP because HTTPS certificate is not valid for alphadoc.plantuml.com."
        )
    )
    p.add_argument(
        "--out-dir",
        help="Output dir (default: <skill>/docs/plantuml.com)",
        default=None,
    )
    p.add_argument("--lang", default="en", help="Language code for alphadoc (default: en)")
    p.add_argument("--page", action="append", help="Page slug to fetch (repeatable; default: curated set)")
    p.add_argument("--overwrite", action="store_true", help="Overwrite existing cached files")
    p.add_argument("--max-pages", type=int, help="Fetch only first N pages (for quick tests)")
    return p


def main() -> int:
    args = build_parser().parse_args()

    skill_dir = _skill_dir()
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (skill_dir / "docs" / "plantuml.com")

    pages = list(args.page or DEFAULT_PAGES)
    if args.max_pages is not None:
        pages = pages[: int(args.max_pages)]

    fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
    ok = 0
    fail = 0

    for page in pages:
        page = page.strip().lstrip("/")
        if not page:
            continue

        out_path = out_dir / f"{page}.md"
        if out_path.exists() and not args.overwrite:
            print(f"skip: {out_path}")
            continue

        upstream_url = f"http://alphadoc.plantuml.com/raw/markdown/{args.lang}/{page}"
        source_url = f"https://plantuml.com/{page}"

        try:
            md = _fetch_markdown(upstream_url)
        except urllib.error.HTTPError as e:
            fail += 1
            print(f"error: {page}: HTTP {e.code} ({upstream_url})", file=sys.stderr)
            continue
        except Exception as e:
            fail += 1
            print(f"error: {page}: {e} ({upstream_url})", file=sys.stderr)
            continue

        title = _extract_title(md, fallback=page)
        _write_doc(out_path=out_path, title=title, source_url=source_url, fetched_at=fetched_at, body=md)
        ok += 1
        print(f"wrote: {out_path}")

    print(f"done: ok={ok} fail={fail} out_dir={out_dir}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
