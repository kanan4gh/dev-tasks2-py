# platform-harness テンプレートガイド

スペック駆動開発（AIコーディングエージェント）のためのDevcontainerスターターテンプレートの使い方ガイドです。特定のクラウドや言語に結びつけず、プロダクトの技術スタックは利用者が決めて追加します。

## このテンプレートについて

以下をすぐに使える状態で提供します:

- **Devcontainer環境**: AIコーディングエージェント・GitHub CLI・ハーネスの道具（uv・ruff・basedpyright）を利用可能
- **スペック駆動開発**: AGENTS.md、Claude Code / Codex / Kiroアダプタ、docs/ひな形、ステアリング、スキル一式
- **ローカル品質ゲート**: GitHub ActionsやLLM headless modeへ依存せず、全員が同じ検証を1コマンド実行可能

この配布物は [platform-harness-template](https://github.com/kanan4gh/platform-harness-template) から提供され、正典と変更受付は [platform-harness](https://github.com/kanan4gh/platform-harness) で管理します。

SDDプロセスの正典はハーネス中立の `AGENTS.md` にあり、各AIコーディングエージェント(ハーネス)固有の運用差分はアダプタが定義します。正典の構想と履歴はplatform-harness側で管理します。

### ハーネスの選択

| ハーネス | アダプタ | 呼び出し方 |
|---------|---------|-----------|
| Claude Code | `CLAUDE.md` + `.claude/` | スラッシュコマンド(`/add-feature` 等)・スキル自動ロード |
| Codex CLI | `.codex/` + `.agents/skills/`(詳細は `.codex/README.md`) | チャットで「add-featureを実行して」等。初回にプロジェクトのtrustが必要 |
| Kiro IDE / CLI | `.kiro/`(詳細は `.kiro/README.md`) | IDEはskills / agents、CLIは`kiro-cli --agent sdd`を使用 |

3ハーネスは同じ正典・手順書・状態遷移CLI・通常／完了lintを共有し、`.steering/`成果物を相互運用できます。Stopフックは使わず、通常の応答終了を妨げません。

### 品質保証

PR前の必須入口は次です。

```bash
uv run python3 scripts/local_quality_gate.py
```

GitHub Actionsは`workflow_dispatch`だけの任意ミラーで、PRやpushでは自動起動しません。ハーネスの権限やフックなどの設定を変えたときは、add-feature手順ステップ4の「人の確認」に従い、対話型IDE / CLIで確認します。従量課金型headless modeを使いません。

## 前提条件

- [Docker](https://www.docker.com/) がインストールされていること
- [VSCode](https://code.visualstudio.com/) + [Dev Containers 拡張](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) がインストールされていること

## セットアップ手順

### 1. テンプレートからリポジトリを作成

[platform-harness-template](https://github.com/kanan4gh/platform-harness-template) の「Use this template」ボタンから新しいリポジトリを作成します。正典への変更提案や不具合報告は [platform-harness](https://github.com/kanan4gh/platform-harness) で行います。

### 2. devcontainerを開く

VSCode でリポジトリを開き、「Reopen in Container」を実行します。

postCreate.sh が自動実行され、以下がインストールされます:
- uv（Pythonパッケージマネージャー）
- ruff・basedpyright

### 3. プロジェクトをセットアップ

選択したAIコーディングエージェントでsetup-projectを実行します。呼び出し方は各アダプタを参照してください。

```
/setup-project
```

対話的に `docs/` 以下の6つのドキュメントを作成します。プロダクトの情報(概要・目的等)は `AGENTS.md` に書かず、これらのドキュメント(概要はPRD)に書きます。技術スタックは `docs/architecture.md` に書き、AGENTS.md には書きません(品質ゲートはハーネスの道具だけで動きます)。`feature/setup-project` ブランチ上で、承認したドキュメントごとにコミットし、最後にローカル品質ゲートを実行し、確認のうえpush・PR作成を行います(GitHub Issueとステアリングは作りません)。ハーネスのアダプタのカスタマイズ等を未コミットのまま実行した場合は、ブランチ作成の直後に独立のコミットになります。手順の正は `docs/procedures/setup-project.md` です。

setup-project のPRをマージした後は、add-feature で機能を実装します。プロダクトの道具の設定(`pyproject.toml`、`.devcontainer/`、`.mcp.json.example` 等)は、技術スタックの切り替えという独立の作業にせず、それを初めて使う機能の作業に含めます(`docs/procedures/add-feature.md` の「プロダクトの道具の導入」)。

### 4. 配布物を外す・変えるとき

配布物は残すのが既定です。外すときは、`docs/procedures/derived-customization.md` の判断基準と修正箇所の一覧に従います。正典から意図的に変えた箇所は `docs/derived-deviations.md` に記録し、次に正典の新しい版を取り込むときに使います(記録する範囲も同じ手順書にあります)。

## 含まれるツール

| ツール | 用途 |
|--------|------|
| AIコーディングエージェント(Claude Code等) | AI駆動開発 |
| GitHub CLI | PR・Issue管理 |
| uv | Pythonパッケージ管理 |
| ruff | Pythonリンター |
| basedpyright | Python型チェッカー |

uv・ruff・basedpyright はハーネスの道具で、プロダクトの技術スタックにかかわらず使います。プロダクトの道具は `docs/architecture.md` に書き、この表には足しません。

## スペック駆動開発フロー

```
1. GitHub Issue を作成
2. /add-feature で機能実装（ステアリングファイル → 実装 → PR）
3. PR をマージ
4. gh release create でリリース
```

詳細は `AGENTS.md` を参照してください。

---

## 開発者（ハーネスエンジニア）向け

正典の `AGENTS.md` を変えたら、先頭の `UPDATED` の日付と理由を更新します。各プロジェクトへは `docs/procedures/derived-project-rollout.md` の同期で届けます。

各環境のカスタマイズは`.claude/README.md`、`.codex/README.md`、`.kiro/README.md`を参照してください。

コマンド・エージェント・スキルの動作説明と、テストコマンドの変更方法やパーミッション設定のカスタマイズ方法を記載しています。
