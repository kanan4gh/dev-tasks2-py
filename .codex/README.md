# .codex/ ディレクトリ ガイド(Codexアダプタ)

このディレクトリと`.agents/skills/`は、SDDハーネスのCodex CLI用アダプタです。プロセスの正典は`AGENTS.md`、手順の正は`docs/procedures/`にあり、ここにはCodex固有の実装だけを置きます。

## 構成

```text
.codex/
├── README.md
└── agents/
    ├── implementation-validator.toml
    └── doc-reviewer.toml
.agents/
└── skills/
    ├── steering/
    ├── distill/
    ├── add-feature/
    ├── review-docs/
    └── setup-project/
```

スキルはチャットで「steeringを実行して」「add-featureを実行して」等と依頼します。スラッシュコマンドではありません。

## trust要件

`.codex/`配下のエージェント定義は、Codex CLIでプロジェクトをtrustした場合にロードされます。Stopフックと`.codex/hooks.json`は配布しないため、フック固有のtrust承認はありません。初回trustは対話型セッションで行います。

## サンドボックスと承認

対話型の Codex CLI では、ワークスペース内に書き込みを許し、追加の権限は要求時に確認する設定を推奨します。次の操作では、計画提示前の作業ツリー作成も含め、サンドボックス外実行の承認を求められることがあります。add-feature の計画そのものの承認方法は [Codex の add-feature スキル](../.agents/skills/add-feature/SKILL.md) のステップ4.5に従います。 [OpenAI の承認とセキュリティ](https://learn.chatgpt.com/docs/agent-approvals-security)

| 操作 | 承認が必要になる理由 |
|---|---|
| `git worktree add`、`git add`、`git commit` | `.git` は書き込み可能なルート内でも保護されます。worktree の Git 管理ファイルの参照先も保護対象です。 |
| `.agents/`、`.codex/` のアダプタ編集 | 書き込み可能なルート直下にあるこれらのディレクトリは保護対象です。 |
| `git push`、`gh pr create` | GitHub への通信が必要です。サンドボックス内でネットワークが使えない場合は承認を求めます。 |
| `uv sync`、`uv lock`、`uv python find`、`uv run` | uv のキャッシュや依存取得の通信がサンドボックスで制限される場合があります。macOS では、`uv sync`、`uv lock`、`uv python find` がシステムのネットワーク設定の取得時に止まることがあります。 |
| ローカル通信を使うテスト | macOS のサンドボックスでは、ループバックアドレスでの待ち受けが制限される場合があります。 |

サンドボックス外のコマンドに保存した許可は、規則に記録された引数列の先頭部分に一致する場合に適用されます。`uv run` に続く引数が異なると、別の承認が必要になることがあります。PR 前は下の環境変数を付けた単一の品質ゲートを使います。環境の準備などでサンドボックス外の実行が必要になり、保存済みの許可が適用されない場合は、その操作に必要な承認を求めます。 [OpenAI のコマンド規則](https://learn.chatgpt.com/docs/agent-configuration/rules)

### uv キャッシュへの書き込み

新しい作業ツリーの最初の同期では、`.venv/` の外にある書き込める場所を uv のキャッシュに指定します。キャッシュを先に `.venv/` の下に作ると、uv が既存のディレクトリを無効な仮想環境として扱うことがあります。macOS では、作業ツリーのルートでたとえば次のように実行できます。

```bash
uv_cache_dir=$(mktemp -d /private/tmp/platform-harness-uv-cache.XXXXXX)
UV_CACHE_DIR="$uv_cache_dir" uv sync --locked
```

対象の作業ツリーで、現在の依存関係に合わせて `uv sync` が済んでいれば、品質ゲートを作業ツリーのルートで次のように実行できます。`UV_CACHE_DIR` を Git が除外する `.venv/` の下に置き、`UV_NO_SYNC=1` で同期済みの仮想環境を使います。環境変数はゲートから起動される `uv run` にも引き継がれます。依存関係やロックファイルを変更したら、先に仮想環境を同期し直します。例の `<ステアリング名>` は、今回の作業のステアリングディレクトリ名へ置き換えます。 [uv の環境変数](https://docs.astral.sh/uv/reference/environment/#uv_no_sync)

```bash
UV_CACHE_DIR=.venv/uv-cache UV_NO_SYNC=1 uv run python3 scripts/local_quality_gate.py --steering <ステアリング名>
```

利用者がローカル CLI の `workspace-write` 設定を管理できる場合、`uv cache dir` でキャッシュ先を確認し、必要に応じてそのディレクトリの絶対パスだけを `~/.codex/config.toml` の追加書き込み先に指定できます。キャッシュへの書き込みが原因の承認を減らすための設定例です。既存の `writable_roots` 配列があればその配列にパスを追加します。権限プロファイル（`default_permissions`）を使う構成にはこの例を併用しません。 [OpenAI の設定リファレンス](https://learn.chatgpt.com/docs/config-file/config-reference)・[uv のキャッシュディレクトリ](https://docs.astral.sh/uv/concepts/cache/#cache-directory)

```toml
approval_policy = "on-request"
sandbox_mode = "workspace-write"

[sandbox_workspace_write]
writable_roots = ["/absolute/path/to/uv-cache"]
```

設定キーはローカルの Codex CLI 0.177.4 の版に対応する公開スキーマで確認しました。実際の承認回数は uv のキャッシュの状態、ネットワーク制限、組織ポリシーによって変わります。この設定例による削減回数は今回の試行では計測していません。 [Codex CLI 0.177.4 の設定スキーマ](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/core/config.schema.json)

## steering状態と検証

CodexはStopフックを使いません。未完了の`active`作業があっても通常の応答は終了できます。

- 意図的中断: `python3 scripts/steering_state.py pause ...`
- 再開: `python3 scripts/steering_state.py resume ...`
- 完了: `python3 scripts/steering_state.py finish --harness Codex`
- 通常診断: `python3 scripts/steering_lint.py`

ローカル品質ゲートは`steering_lint.py --require-complete`を1回起動し、全履歴の通常規則と対象ステアリングの完了規則を同じ走査で評価します。

## Claude Codeアダプタとの差分

| 項目 | Claude Code | Codex |
|---|---|---|
| Stopフック | なし | なし |
| サブエージェント | `.claude/agents/*.md` | `.codex/agents/*.toml` |

状態遷移・通常lint・完了lintはハーネス中立スクリプトを共有するため、上記のUI差が成果物の意味を変えることはありません。
