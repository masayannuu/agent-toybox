# Docs (ローカルキャッシュ)

この Skill は PlantUML Standard Library（stdlib）関連の公式ドキュメントを **ローカルへ取得して検索**できます。

- 公開リポジトリには、plantuml.com / alphadoc のドキュメント本文を同梱しません。
- `skills/plantuml-stdlib/docs/plantuml.com/` は `gitignore` 対象です。

取得（任意）:

```bash
mise run plantuml-stdlib-docs-fetch
```

取得後の検索:

```bash
python scripts/search_docs.py "stdlib include"
```

