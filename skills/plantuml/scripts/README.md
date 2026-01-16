# Skill Scripts

This directory contains helper tools for working with this skill.

## fetch_docs.py

PlantUML 公式ドキュメント（alphadoc）の Markdown をローカルへ取得して、`search_docs.py` で検索できるようにします。

**Usage:**
```bash
python scripts/fetch_docs.py
```

**Notes:**
- 取得したファイルは `docs/plantuml.com/` に保存されます（この repo では `gitignore` 対象）。
- alphadoc は HTTPS 証明書が無効なため、HTTP で取得します。

## search_docs.py

Full-text search across all documentation files.

**Usage:**
```bash
python scripts/search_docs.py "<query>" [options]
```

**Options:**
- `--max-results N` - Limit number of results (default: 10)
- `--json` - Output as JSON
- `--skill-dir PATH` - Specify skill directory (default: auto-detected)

**Examples:**
```bash
# Swimlanes (Activity Diagram beta)
python scripts/search_docs.py "Swimlanes |Swimlane| alias"

# Styling and themes
python scripts/search_docs.py "!theme %get_all_theme"

# JSON output
python scripts/search_docs.py --max-results 5 --json "activityDiagram <style>"
```

## plantuml_server.py

Validate/format/render PlantUML locally via the official CLI (Docker image; no public server; no local Java required).

**Recommended (one command):**
```bash
python scripts/plantuml_server.py build path/to/diagram.puml
```

This will:
- format the `.puml` (best-effort)
- validate it (writes `<diagram>.validation.txt`)
- render it (writes `<diagram>.png` by default)

**Individual commands:**
```bash
python scripts/plantuml_server.py format  path/to/diagram.puml
python scripts/plantuml_server.py validate path/to/diagram.puml --out path/to/diagram.validation.txt
python scripts/plantuml_server.py render  path/to/diagram.puml --format png --out path/to/diagram.png
```

**Notes:**
- First run may pull the Docker image.
- If you need Japanese/CJK fonts, build the bundled image once:
  - `docker build -t agent-toybox-plantuml:latest -f skills/plantuml/scripts/docker/Dockerfile skills/plantuml/scripts/docker`
  - The script prefers `agent-toybox-plantuml:latest` automatically if it exists.
- Override the image with `PLANTUML_DOCKER_IMAGE=plantuml/plantuml:<tag>`.
