# Docs (ローカルキャッシュ)

この Skill は構文検索用に PlantUML 公式ドキュメントを **ローカルへ取得して検索**できます。

- 公開リポジトリには、plantuml.com / alphadoc のドキュメント本文を同梱しません（転載リスク回避）。
- `skills/plantuml/docs/plantuml.com/` は `gitignore` 対象です。

取得（任意）:

```bash
mise run plantuml-docs-fetch
```

取得後の検索:

```bash
python scripts/search_docs.py "activityDiagram fork"
```

