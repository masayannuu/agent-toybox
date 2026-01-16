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
# Find stdlib include hints
python scripts/search_docs.py "stdlib"

# List stdlib names (preprocessing builtin)
python scripts/search_docs.py "%get_all_stdlib"
```
