# .claude/ ディレクトリ ガイド

このディレクトリはClaude Codeのカスタマイズファイル一式です。ハーネスエンジニア（Claude Code環境の設定・拡張を行う人）向けのリファレンスです。

## ディレクトリ構成

```
.claude/
├── README.md              # このファイル
├── settings.json          # Claude Code設定（パーミッション）
├── hooks/                 # フックの置き場（登録なし。.gitkeepだけ）
├── commands/              # スラッシュコマンド（/コマンド名で呼び出す）
│   ├── setup-project.md   # /setup-project
│   ├── add-feature.md     # /add-feature
│   └── review-docs.md     # /review-docs
├── agents/                # サブエージェント定義
│   ├── doc-reviewer.md
│   └── implementation-validator.md
└── skills/                # スキル定義（Skill()で呼び出す）
    ├── steering/
    ├── distill/
    ├── prd-writing/
    ├── functional-design/
    ├── architecture-design/
    ├── repository-structure/
    ├── development-guidelines/
    └── glossary-creation/
```

---

## settings.json

パーミッション(スキル8つ+検証系・読み取り系コマンドのallow)を登録している。フックは登録しない。

**設計方針**: `defaultMode` は設定しない(通常モード)。「読み取り・検証=自動 / 書き込み・外部操作=都度確認」の境界で allow リストを構成する。完全自動実行フロー(`/add-feature`)と bypassPermissions の組み合わせはガードレールゼロになるため採用しない。allow の追加は `/fewer-permission-prompts` による実績ベースで行う。

### 設定の意味

| 項目 | 値 | 説明 |
|------|----|------|
| `permissions.allow` | スキル8つ | ドキュメント作成6+steering+distillは確認なしに実行される |
| `permissions.allow` | `uv run pytest*` 等の検証系、`git status/diff/log` の読み取り系 | 副作用のないコマンドのみ自動実行 |

### フック（hooks/）

フックは登録していない。tasklistの更新漏れは、`scripts/steering_state.py`の完了遷移と`scripts/steering_lint.py`の完了検査が止める。`hooks/.gitkeep`は、`pyproject.toml`の型検査の対象にあるフォルダーを残すために置く。

- Stopイベントへは登録しない。応答終了は状態変更や完了判定の契機ではない
- 派生でフックを足すときは、スクリプト・テスト・`settings.json`の登録をそろえ、フックの不具合で作業を止めない(fail-open)ように書く。`python3`で直接起動するフックは、macOS標準のPython 3.9でも動くように書き、起動して確かめる(構文とimportのエラーはfail-openでは防げない)
- 権限やフックを変えたら、add-feature 手順ステップ4の「ハーネスの設定を変える機能」に従って人が確かめる

### settings.local.json について

個人環境のパーミッション設定（例: `gh issue *` の許可）は `settings.local.json` に記述します。このファイルは `.gitignore` で除外されているため、リポジトリにはコミットされません。

---

## コマンド（commands/）

Claude Code の対話セッションで呼び出します。

| 呼び出し | 用途 | 共通手順 | Claude Code の割り当て |
|---|---|---|---|
| `/setup-project` | 初回セットアップで永続ドキュメントを作成 | [setup-project 手順](../docs/procedures/setup-project.md) | [setup-project.md](commands/setup-project.md) |
| `/add-feature ユーザー認証` | 計画の承認を経て機能を追加 | [add-feature 手順](../docs/procedures/add-feature.md) | [add-feature.md](commands/add-feature.md) |
| `/review-docs docs/product-requirements.md` | ドキュメントを詳細レビュー | [review-docs 手順](../docs/procedures/review-docs.md) | [review-docs.md](commands/review-docs.md) |

---

## エージェント（agents/）

サブエージェントは専用のコンテキストで動作するため、メインエージェントのコンテキストを消費しません。`/add-feature` や `/review-docs` コマンドから自動的に起動されます。

### モデル配分表

役割ごとに必要な能力とトークン消費のプロファイルが異なるため、以下の配分を既定とする:

| 役割 | 担当 | モデル | 根拠 |
|------|------|--------|------|
| 統合・判断・実装 | メインエージェント | ユーザー選択（最上位推奨） | 全体文脈の保持と最終判断の質が成果物の質を決める |
| 調査 | `Explore`（ビルトイン） | sonnet（起動時に指定） | 大量のファイルを読む=トークン消費大、判断は浅い |
| 計画 | `Plan`（ビルトイン） | 既定（メイン継承） | 計画の質は判断力に依存する |
| 判断を伴うレビュー | doc-reviewer / implementation-validator | sonnet（frontmatterで明示） | スコープ限定の深い推論。**著者(メイン)と別モデルにすることで誤り相関を低減する狙いも含む** |
| 軽量な形式チェック | （将来追加時） | haiku | 定型判定に高い判断力は不要 |
| 蒸留の分類 | `/distill` 実行主体 | 既定 | 環流はプラットフォーム全体に波及するため、上位モデルのセッションでの実行を推奨 |

**根拠の要点**:
- **コスト構造**: トークンを大量に消費する仕事（調査）を軽いモデルへ、高価なモデルには結論だけを渡す。メインの記憶も調査ノイズで埋まらない
- **モデル多様性**: 同一モデルは同じ盲点を持ちやすい。検証を著者と別モデルに担わせると、著者が「自然」と思い込んだ誤りを拾える（実例: メインの実装に混入した観点名の用語ゆれを、Sonnet製validatorが検出）

調査・計画はビルトインの `Explore` / `Plan` エージェントを優先し、同等の自作エージェントを作らない（ビルトイン優先原則）。

### `doc-reviewer`

- **モデル**: Claude Sonnet
- **用途**: `/review-docs` コマンドから呼び出され、ドキュメントを5観点（完全性・明確性・一貫性・実装可能性・測定可能性）で評価してレポートを作成する
- **観点の正**: `docs/procedures/review-docs.md`(エージェント定義はそれを参照する役割宣言のみ)

### `implementation-validator`

- **モデル**: Claude Sonnet
- **用途**: `/add-feature` の4段検証・段4で呼び出される。ステアリングファイル（requirements.md / design.md / tasklist.md）と実装の整合性検証に特化
- **観点の正**: `docs/procedures/validate-implementation.md`(エージェント定義はそれを参照する役割宣言のみ)

---

## スキル（skills/）

スキルはClaude Codeの内部で `Skill('スキル名')` として呼び出されます。**プロセス系スキル(steering / distill)は、手順の正である `docs/procedures/` の手順書を参照する薄いラッパ**です(ハーネス換装第3弾。SKILL.mdにはfrontmatterとClaude固有注記のみを置く)。ドキュメント作成系スキルは従来どおり `SKILL.md`（手順）とテンプレートで構成されています。

### `steering` スキル

**最重要スキル**。スペック駆動開発の中核を担います。

**3つのモード**:

| モード | 呼び出しタイミング | 主な動作 |
|--------|-----------------|---------|
| 計画モード | `/add-feature` 開始時 | `.steering/` にステアリングファイル（requirements.md・design.md・tasklist.md の3ファイル）を生成 |
| 実装モード | タスク実行中 | tasklist.mdをリアルタイムで更新（`[ ]`→`[x]`）し、進捗を追跡 |
| 振り返りモード | 実装フェーズと4段検証フェーズの完了後 | tasklist.mdの振り返りセクションに完了日・学びを記録 |

**手順の正**: `docs/procedures/steering.md`(SKILL.mdはそれを参照するラッパ)

**テンプレートファイル** (`docs/procedures/templates/`):
- `requirements.md` - ステアリング要求定義のひな形
- `design.md` - 実装設計のひな形
- `tasklist.md` - タスクリストのひな形

**設計上の重要原則**: `active`は作業中、`paused`は中断記録付き中断、`complete`は全チェックと振り返りが完了した状態です。通常の応答終了は状態を変えず、Stopフックで妨げません。スキップは技術的な理由がある場合だけ許可し、状態遷移CLIと通常／完了lintが決定論的に検証します。

---

### `distill` スキル

**用途**: 進化のサイクル「④蒸留」の半自動化。`.steering/*/tasklist.md` の振り返りを横断収集し、環流3基準(普遍性・再現性・抽象性)で分類して `.steering/distill-YYYYMMDD.md` に蒸留レポートを出力する。環流候補には platform-harness へのPR下書き(変更対象ファイル+変更案)が付く。

**実行タイミング**: プロジェクトの節目、platform-harness 更新前の棚卸し、またはユーザーの指示。

**重要**: PR作成の最終判断は人間が行う。スキルは候補の提示まで。処理済みディレクトリをレポートに記録するため、再実行時は未処理分のみ扱う(冪等)。

---

### ドキュメント作成スキル（6種）

`/setup-project` コマンドから順番に呼び出され、`docs/` 以下の永続ドキュメントを作成します。各スキルは `SKILL.md`（手順）・`guide.md`（作成指針）・`template.md`（ひな形）で構成されています。

| スキル名 | 生成ファイル | 概要 |
|---------|------------|------|
| `prd-writing` | `docs/product-requirements.md` | ユーザーストーリー・受け入れ条件・成功指標を含むPRD |
| `functional-design` | `docs/functional-design.md` | 機能一覧・入出力・UIフロー |
| `architecture-design` | `docs/architecture.md` | システム構成・技術スタック・インフラ構成・データ設計 |
| `repository-structure` | `docs/repository-structure.md` | ディレクトリ構造・命名規則・依存関係ルール |
| `development-guidelines` | `docs/development-guidelines.md` | ブランチ戦略・コーディング規約・テスト方針・デプロイ手順 |
| `glossary-creation` | `docs/glossary.md` | プロジェクト固有用語の定義・ユビキタス言語 |

---

## このテンプレートをカスタマイズする場合

### テストコマンドを変更する（他スタックへの複製時）

[AGENTS.md の「ハーネスの必須コマンド」](../AGENTS.md#ハーネスの必須コマンド)にある `uv run pytest` / `uv run ruff check .` / `uv run basedpyright` などは、ハーネス自身（`scripts/`・`tests/`）を検証するコマンドです。プロダクトが Python 以外でも削除しません。

プロダクトの検査（例: Node.js なら `npm test`、`npm run lint`）は、この一覧に足さず、`docs/development-guidelines.md` のプロダクトの確認コマンドに書きます。[add-feature 手順の段1](../docs/procedures/add-feature.md#段1-静的検証)は、両方を実行します。プロダクトの道具の設定の対象ファイルは、`docs/procedures/product-tooling.md` にあります。

**注意**: 技術スタック（`docs/architecture.md`）と確認コマンドの不整合は検証層を無効化します。道具を入れる・変えるときは、`docs/procedures/add-feature.md` の「プロダクトの道具の導入」に従って確認コマンドも直してください。

### 新しいスキルを追加する

1. プロセス系(他ハーネスでも使う手順)の場合、手順本文は `docs/procedures/新手順名.md` に置き、`skills/新スキル名/SKILL.md` はそれを参照する薄いラッパにする。Claude専用スキルなら `SKILL.md` に直接書いてよい
2. 必要に応じてテンプレートを追加(プロセス系は `docs/procedures/` 側に同居)
3. `settings.json` の `permissions.allow` に `"Skill(新スキル名)"` を追加
4. 呼び出し元コマンドやスキルから `Skill('新スキル名')` で参照

### パーミッションを追加する

`settings.json` に追記するか、個人設定なら `settings.local.json` に記述します:

```json
{
  "permissions": {
    "allow": [
      "Bash(uv *)",
      "Bash(gh *)"
    ]
  }
}
```
