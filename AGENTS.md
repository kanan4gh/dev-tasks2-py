# エージェント向けプロジェクト規範（SDDプロセス正典）

本書はSDDハーネスの**ハーネス中立な正典**である。AIコーディングエージェント(ハーネス)固有の運用差分は、各ハーネスのアダプタファイル(例: Claude Code の `CLAUDE.md`)が本書への追記として定義する。

---

# 汎用層（AIエージェントとの協働原則）

<!-- SOURCE: github.com/kanan4gh/platform-harness -->
<!-- UPDATED: 2026-12-24 (末尾の「補足」から、まれな場面の説明を外した。併用規約は「ハーネスの併用規約」に残した) -->

## スペック駆動開発の基本原則

### 基本フロー

1. **ドキュメント作成**: 永続ドキュメント(`docs/`)で「何を作るか」を定義
2. **作業計画**: ステアリングファイル(`.steering/`)で「今回何をするか」を計画
3. **実装**: tasklist.mdに従って実装し、進捗を随時更新
4. **検証**: テストと動作確認
5. **更新**: 必要に応じてドキュメント更新
6. **PR作成・マージ**: フィーチャーブランチからPRを作成し、mainにマージ
   - **機能実装コードを直接 main にコミット・プッシュしない**
7. **リリース**: PRマージ後、リリースコマンドを実行
   - リリース前に関連 GitHub Issues をクローズする

### 重要なルール

#### 永続ドキュメント作成時

**1ファイルずつ作成し、必ずユーザーの承認を得てから次に進む**

承認は選択肢(承認して次へ/修正を指示する/スキップ)を明確に提示して確認し、ユーザーの回答を得てから次に進む:

```
「[ドキュメント名]の作成が完了しました。内容を確認してください。
承認いただけたら次のドキュメントに進みます。」
```

ハーネスが構造化された承認UI(選択式の質問ツール等)を提供する場合はそれを優先する。利用方法はハーネスアダプタが定義する。

#### 実装前の確認

新しい実装を始める前に、必ず以下を確認:

1. 本書(AGENTS.md)と、使用中ハーネスのアダプタ追記を読む
2. 関連する永続ドキュメント(`docs/`)を読む
3. 既存の類似実装を検索する
4. 既存パターンを理解してから実装開始

#### ステアリングファイルの作成規則

作業ごとに `.steering/[YYYYMMDD]-[タスク名]/` を作成:

- `requirements.md`: 今回の要求内容（関連IssueのURLを必ず記載）
- `design.md`: 今回の決定事項(選んだ案・理由・却下案。永続文書の構成は書き写さない)
- `tasklist.md`: 具体的なタスクリスト(実装の順序はここだけに書く)

どの作業でも上記3ファイルを作る。書き方の正は `docs/procedures/steering.md` のモード1にある。

命名規則: `20250115-add-user-profile` 形式

**IssueとステアリングはセットでGitHub Issueを先に作成し、ステアリングの `requirements.md` に紐づける。**(初回セットアップの setup-project は例外で、Issue とステアリングを作らない。理由と作業単位は `docs/procedures/setup-project.md` の「作業単位」を参照)

#### ステアリング手順の実行

**作業計画・実装・検証は steering 手順に従う。**

- **作業計画時**: steering 手順のモード1(ステアリングファイル作成)
- **実装時**: steering 手順のモード2(実装とtasklist.md更新管理)
- **検証時**: steering 手順のモード3(振り返り)

steering 手順の実体は `docs/procedures/steering.md`(テンプレートは `docs/procedures/templates/`)にある。呼び出し方法(エントリポイント)は各ハーネスのアダプタが定義する。

#### 品質ゲートと実機受け入れ

- **必須の正**: `uv run python3 scripts/local_quality_gate.py`で、テスト・lint・型検査・steering規律と、派生ではハーネスのファイルが取り込んだリリースと同一であること(`docs/procedures/derived-customization.md` の「ハーネスゾーンの同一性の検査」)をローカル検証する(外部自動化の方針の正は `docs/external-automation-policy.md`)
- **作業状態**: tasklist.mdの`active / paused / complete`をsteering手順で遷移する。通常の応答終了は状態変更ではなく、意図的な中断だけを`paused`と中断記録で表す
- **通常/完了lint**: 作業中は通常lintが正当な未完了を許容し、PR前のローカル品質ゲートは明示対象だけ`complete`を要求する
- **GitHub Actions**: 自動起動しない任意の手動ミラーであり、成功をPR完了の必須証拠にしない
- **実機での確認**: LLMの判断やハーネスの画面・権限の確認は、利用許可済みのIDEまたは対話型CLIで行う(いつ何を見るかはadd-feature手順の「人の確認」)。従量課金型LLM headless modeを使わない
- Stopフックによる応答終了ブロックは使わない。各ハーネスの差にかかわらず、状態遷移スクリプトとローカル品質ゲートを決定論的な共通経路とする

## ディレクトリ構造

### 永続的ドキュメント(`docs/`)

アプリケーション全体の「何を作るか」「どう作るか」を定義:

#### 下書き・アイデア（`docs/ideas/`）
- 壁打ち・ブレインストーミングの成果物
- 技術調査メモ
- 自由形式（構造化は最小限）
- `/setup-project`実行時に自動的に読み込まれる

#### 正式版ドキュメント（推奨セット）
- **product-requirements.md** - プロダクト要求定義書
- **functional-design.md** - 機能設計書
- **architecture.md** - 技術仕様書
- **repository-structure.md** - リポジトリ構造定義書
- **development-guidelines.md** - 開発ガイドライン
- **glossary.md** - ユビキタス言語定義

置き場は `docs/` 直下とする。プロダクトによって不要なものは省略し、必要なものを追加してよい。追加する文書も `docs/` 直下に置き、本書への登録は要らない(`docs/` 直下のMarkdownは、add-feature 手順ステップ4の対象文書になる)。プロダクトの情報(概要・目的・利用者等)は本書に書かず、これらの永続的ドキュメント(概要は `product-requirements.md`)に書く。

追加例:
- **game-design.md** - ゲームメカニクス・レベル設計（ゲーム開発の場合）
- **api-design.md** - エンドポイント設計（API公開の場合）
- **onboarding.md** - メンバー向け入門ガイド（チーム開発の場合）

### 作業単位のドキュメント(`.steering/`)

特定の開発作業における「今回何をするか」を定義:

- `requirements.md`: 今回の作業の要求内容
- `design.md`: 今回の決定事項
- `tasklist.md`: タスクリスト

`.steering/` の作業ディレクトリは Git で追跡し、履歴として保持する(`.gitignore` の例やツールの既定で除外して履歴を失わない)。

### 手順書(`docs/procedures/`)

SDDプロセスの各手順(steering / distill / add-feature / review-docs / validate-implementation / setup-project)のハーネス中立な手順書と、ステアリング用テンプレート(`templates/`)を置く。**手順の正はここにあり**、各ハーネスのスキル・コマンド・カスタムプロンプトは手順書を参照する薄いラッパとして実装する。

### ツール設定

外部システムへアクセスするツール(MCPサーバー等)の設定形式はハーネス固有のため、各ハーネスのアダプタが定義する。ツール層の考え方は [platform-harnessのharness-engineering.md](https://github.com/kanan4gh/platform-harness/blob/main/docs/ideas/harness-engineering.md) のツール層セクションを参照。

## 開発プロセス

### 日常的な使い方

**基本は普通に会話で依頼してください:**

```bash
# ドキュメントの編集
> PRDに新機能を追加してください
> architecture.mdのパフォーマンス要件を見直して
> glossary.mdに新しいドメイン用語を追加

# 機能追加(定型フローはエントリポイント)
> /add-feature ユーザープロフィール編集

# 詳細レビュー(詳細なレポートが必要なとき)
> /review-docs docs/product-requirements.md
```

`/setup-project` `/add-feature` `/review-docs` は各ハーネスが同名のエントリポイントとして提供する。

**ポイント**: スペック駆動開発の詳細を意識する必要はありません。エージェントが適切な手順を判断して参照します。

## ドキュメント管理の原則

### 永続的ドキュメント(`docs/`)

- 基本設計を記述
- 頻繁に更新されない
- プロジェクト全体の「北極星」

### 作業単位のドキュメント(`.steering/`)

- 特定の作業に特化
- 作業ごとに新規作成
- 履歴として保持

## 記憶層の運用

セッションをまたぐ知見は、使用中ハーネスが提供する記憶機能に記録する(自作の `memory/` ディレクトリは作らない。具体的な機構はハーネスアダプタが定義する)。ハーネスが記憶機能を提供しない場合は、`.steering/` の振り返りへの記録で代替する。

- **書くべきもの**: セッションをまたいで必要になるユーザー決定・まだドキュメント化されていない作業方針
- **書かないもの**: リポジトリが既に記録しているもの(コード・docs/・git履歴・.steering/)
- `/distill` が分類した「プロジェクト内知見」は、セッション横断で有用なものに限り保存を提案する

---

# ハーネスの道具と運用

本書にはプロジェクトの内容を書かない。プロダクトの技術スタックは `docs/architecture.md`、プロダクトの確認コマンド(ローカル品質ゲートに含まれない検査)は `docs/development-guidelines.md` が正であり、本書に写さない。エージェント向けのプロジェクト固有の約束(例: 機密情報を扱わない)も `docs/development-guidelines.md` に書く。プロダクトの道具の設定は、それを初めて使う機能の作業に含める(`docs/procedures/add-feature.md` の「プロダクトの道具の導入」)。

## ハーネスの道具（固定）

ハーネス自身(`scripts/`・`tests/`)を動かす道具である。プロダクトの技術スタックにかかわらず残し、書き換えない。プロダクトが Python 以外でも、`pyproject.toml` の dev 依存・`uv.lock`・`scripts/` を削除しない。

- Python 3.12
- パッケージマネージャー: uv
- テスト: pytest
- 型チェック: basedpyright
  - テストで動的モジュールロード(importlib)を使う場合、reportAny警告が大量に出るため `typeCheckingMode = "standard"` を既定とする(pyproject.toml)
- リンター: ruff(`select = ["E", "F", "I"]` を明示する。pyproject.toml)

## ハーネスの必須コマンド

```bash
uv sync              # 依存関係インストール
uv run pytest        # テスト実行
uv run ruff check .  # リント
uv run basedpyright  # 型チェック
python3 scripts/steering_lint.py  # ステアリング規律lint
python3 scripts/harness_checksum_lint.py  # ハーネスのファイルの同一性(派生。正典ではスキップ)
uv run python3 scripts/local_quality_gate.py  # 必須の単一ローカル品質ゲート
```

## アプリのテストの置き場

`tests/` 直下の `adapters/`・`automation/`・`lint/`・`procedures/` は、ハーネスのテストが使う。同期で正典の内容に置き換わるため、アプリのテストを混ぜない。

**Python のアプリのテストは `tests/app/` に置く。** 種類で分けるときは、その下に作る(例: `tests/app/unit/`、`tests/app/integration/`)。品質ゲートの pytest・ruff・basedpyright の対象になる。

- **`conftest.py` は `tests/app/` 以下に置く**。`tests/` 直下に置くと、fixture や hook がハーネスのテストにも効く
- **`tests/app/` 以下に `__init__.py` を置かない**。置くと、テストが `app` パッケージとして import され、プロダクトの `app` パッケージと衝突することがある
- **テストのファイル名は `tests/` 全体で重ならないようにする**(例: `test_app_*.py`。`tests/app/` の中でも同じ名前を使わない)。`__init__.py` がない場合、pytest の既定の import 方式では、同じ名前のファイルが別のディレクトリにあると収集エラーになる
- `pyproject.toml` の pytest の設定は、ハーネスのテストにも効く。変えたら、ハーネスのテストも通ることを確かめる

Python 以外のテストは、その言語の標準の配置でよい(ハーネスが使うディレクトリには置かない)。すでに別の場所にテストがある派生プロジェクトは、移動しなくてよい。この規則は派生プロジェクトの文書に写さず、ここを参照する。

## PR・リリースフロー

### PR作成
- `gh pr create` でフィーチャーブランチからPRを作成し、mainにマージ

### リリース
- `gh release create` でGitHub Releaseを作成
- リリース前に関連 GitHub Issues をクローズする（`gh issue close <番号>`）

## ハーネスの併用規約

使うハーネスを足す・換えるときも、本書は変えず、アダプタを追加・調整する(`docs/harness-guide.md` の「ハーネスの選択」)。併用するときは次に従う。

- 使用ハーネスは tasklist.md の作業状態に記録する。作業の途中でハーネスを切り替えるときは、`pause` と `resume` を経て作業履歴に残す(蒸留時にハーネス差を分析するため)
- tasklistの更新を促す機構はない。どのハーネスでもリアルタイム更新を自律的に徹底する
- 中断・再開・完了は全ハーネスで同じ状態遷移スクリプトを使い、ローカル品質ゲートを共通の最終ゲートとする
