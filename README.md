# agent-toybox

公開しても問題ない Agent Skills（Codex / Claude）と、スキルを回帰テストする小さな eval ハーネスをまとめたリポジトリです。
個人の遊び場なので仕様はたまに変わりますが、「これは使えそう」というものを少しずつ追加していきます。

> 公開リポジトリです。秘密情報、内部URL、顧客データ、特定ドメインに依存する例は追加しないでください。

## ディレクトリ構成

- `skills/`：Skills（ここをコピーして使います）
- `.codex/skills` → `../skills`：Codex 向け（シンボリックリンク）
- `.claude/skills` → `../skills`：Claude 向け（シンボリックリンク）
- `tools/`：共有 CLI（`skill_eval.py`, `plantuml_server.py`, `skills_install.py` など）
- `eval/suites/`：評価スイート（YAML）
- `eval/runs/`：評価の生成物（gitignore）

## Skill のフォルダ構成

このリポジトリでは、Skill を `skills/<name>/` の 1 フォルダにまとめます。
そのまま別リポジトリへコピーして使える形を想定しています。

- `skills/<name>/SKILL.md`：エージェントが従う指示（frontmatter に `name` / `description`）
- `skills/<name>/scripts/`：任意の補助 CLI（docs 検索 / ビルド補助など）
- `skills/<name>/docs/`：任意の参照（公開可否は各ドキュメントのライセンスに従う）

## このリポジトリに入っている Skills / スイート / テスト

Skills:

- `skills/plantuml/`：PlantUML 図（特にスイムレーン付きフロー）生成 + ローカルDocker実行（format/validate/render）
- `skills/plantuml-stdlib/`：PlantUML 標準ライブラリ（stdlib）の `!include <...>` 探し

eval suites:

- `eval/suites/plantuml/core.yaml`：基本（sequence/state/activity）
- `eval/suites/plantuml/swimlane-advanced.yaml`：スイムレーン強め（style/partition/repeat/fork 等）

tests:

- `tests/test_skill_eval_core.py`：suite パース / 出力抽出 / report 生成のユニットテスト

## 必要なもの

- `mise`
- `uv`（`mise install` で入ります）
- Docker（例: PlantUML validator をローカルで実行するため。公開サーバーは使いません）
- `codex` CLI（eval 実行時に使用）

## クイックスタート（eval を動かす）

```bash
mise install
mise run skill-eval -- --suite eval/suites/plantuml/core.yaml
```

結果は `eval/runs/<run_id>__<suite>/report.md` と `report.json` に出ます（`eval/runs/` は gitignore）。

## 他リポジトリで Skills を使う（コピー配置）

このリポジトリの `skills/` を、任意のリポジトリへコピー配置できます。

注意: `mise run skills-install ...` はこのリポジトリ側で `mise install` 済みが前提です（内部で `uv run` を使います）。
`mise` を使わないなら、下の `python tools/skills_install.py ...` でも同じことができます。

```bash
# Codex
mise run skills-install -- --platform codex --target /path/to/your-repo

# Claude
mise run skills-install -- --platform claude --target /path/to/your-repo

# 特定スキルのみ
mise run skills-install -- --platform codex --target /path/to/your-repo --skill plantuml
```

`mise` を使わない場合（Python 3.10+）:

```bash
python tools/skills_install.py install --platform codex --target /path/to/your-repo
python tools/skills_install.py install --platform claude --target /path/to/your-repo --skill plantuml
```

## Skill を追加する（作者向け）

1. `skills/<name>/SKILL.md` を追加（frontmatter に `name` / `description`）
2. 必要なら `skills/<name>/scripts/` を追加（任意）
3. 必要なら `skills/<name>/docs/` を追加（任意・公開可否はライセンスに従う）
4. `eval/suites/<name>/...yaml` を追加（`skill:` / `output:` を明記）
5. プロンプトや例は公開してよい内容にする（秘密情報や特定ドメインの固有情報なし）

## eval を拡張する（設計余白）

eval はスキル非依存の “コア” と、スキル依存の “プラグイン（validator）” に分けています。

- コア：`tools/skill_eval_core/`（YAML パース / prompt / extract / checks / report / codex runner）
- validator：`tools/skill_eval_core/validators/`（例: PlantUML）

新しい validator を追加したい場合は、`Validator` を実装して registry に登録します。

## 外部ドキュメント（同梱しない）

`skills/plantuml/docs/plantuml.com/` のような公式サイト本文のスナップショットは、このリポジトリには同梱しません。
必要な場合のみ、ローカルに取得して検索します（取得先: alphadoc / PlantUML wiki）。

```bash
mise run plantuml-docs-fetch
mise run plantuml-stdlib-docs-fetch
```

取得した docs キャッシュは `gitignore` 対象です。
また、`skills-install` は `docs/plantuml.com/` をコピーしません（必要なら対象リポジトリ側で再取得してください）。

## 例: PlantUML（含まれるスキル）

日本語フォント入りのローカル描画用イメージを用意したい場合:

```bash
mise run plantuml-image-build
```

ローカルで format / validate / render（公開サーバーは不使用）:

```bash
mise run plantuml-build path/to/diagram.puml
```

## 開発者向け（テスト）

```bash
mise run test
```

## ライセンス

MIT
