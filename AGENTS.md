<INSTRUCTIONS>
# agent-toybox — Agent instructions (Codex)

This repository is **public-facing**. Treat everything here as publishable.

## Repo map (what goes where)
- `skills/plantuml/` — PlantUML skill + local Docker runner (format/validate/render)
- `skills/plantuml-stdlib/` — PlantUML stdlib lookup skill
- `.codex/skills` → `../skills` — Codex向けの参照先（シンボリックリンク）
- `.claude/skills` → `../skills` — Claude向けの参照先（シンボリックリンク）
- `tools/` — shared CLI wrappers (`skill_eval.py`, `plantuml_server.py`, `skills_install.py`)
- `eval/suites/` — evaluation suites (YAML; prompts must be generic/public-safe)
- `eval/runs/` — generated artifacts (ignored by git)

## Non-negotiable
- **No public PlantUML server** usage; run PlantUML locally via Docker only.
- Do not add secrets, internal URLs, customer data, or domain-specific prompts/examples.
- Do not commit generated artifacts (`eval/runs/` etc.).

## Tooling
- Use `mise` for tool versions and task runner.
- Use `uv` for Python execution (no global installs).

## Common commands
- `mise install`
- `mise run plantuml-image-build` (build local image with Japanese fonts)
- `mise run plantuml-build path/to/diagram.puml` (format → validate → render png)
- `mise run plantuml-docs-fetch` (fetch third-party docs locally; gitignored)
- `mise run skill-eval -- --suite eval/suites/plantuml/core.yaml`
- `mise run skills-install -- --platform codex --target /path/to/repo` (copy skills into another repo)

## Docker image
- Default prefers local `agent-toybox-plantuml:latest` if present, otherwise `plantuml/plantuml:latest`.
- Override with `PLANTUML_DOCKER_IMAGE=<image>`.
</INSTRUCTIONS>
