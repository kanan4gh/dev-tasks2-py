# リポジトリ構造定義書 (Repository Structure Document)

## 本書の役割

本書は、TaskCLIリポジトリ内の主要な成果物、Pythonパッケージのレイヤー、CLIとMCPの入口、テスト・SDDハーネス・品質スクリプトの配置を定める。機能仕様は `docs/functional-design.md`、技術選定と永続化方式は `docs/architecture.md`、開発手順は `docs/development-guidelines.md` を正とする。

構造図は配置判断に必要な粒度を保ち、テスト件数や個別手順ファイル数のように頻繁に変わる値は固定しない。

---

## プロジェクト構造

```text
dev-tasks2-py/
├── src/
│   ├── task_cli/                         # CLIと共有ドメインのパッケージ
│   │   ├── __init__.py
│   │   ├── exceptions.py                 # AppError / NotFoundError / StateConflictError
│   │   ├── duration.py                   # CLI・MCP共通の時間変換
│   │   ├── cli/                          # CLI入口、表示、依存組み立て
│   │   │   ├── __init__.py
│   │   │   ├── main.py
│   │   │   ├── deps.py
│   │   │   ├── editor.py
│   │   │   ├── renderer.py
│   │   │   ├── shell.py
│   │   │   └── commands/
│   │   │       ├── __init__.py
│   │   │       ├── add.py / edit.py / list.py / show.py
│   │   │       ├── start.py / done.py / archive.py / delete.py
│   │   │       ├── move.py / inbox.py / project.py
│   │   │       ├── schedule.py / search.py / onboard.py
│   │   │       ├── daily.py / time.py / shell.py
│   │   │       └── migrate.py / reset.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── task.py                   # Task、設定、列挙型
│   │   │   ├── daily.py                  # ルーティーンと日別ログ
│   │   │   └── time.py                   # 作業セッションとタイマー状態
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── task_manager.py
│   │   │   ├── global_config_service.py
│   │   │   ├── project_service.py
│   │   │   ├── daily_service.py
│   │   │   └── timer_service.py
│   │   ├── storage/
│   │   │   ├── __init__.py
│   │   │   ├── atomic.py
│   │   │   ├── file_storage.py
│   │   │   ├── global_config_storage.py
│   │   │   ├── routine_storage.py
│   │   │   ├── daily_log_storage.py
│   │   │   └── timer_storage.py
│   │   └── usecases/
│   │       ├── __init__.py
│   │       ├── project_target.py
│   │       ├── task_crud_usecase.py
│   │       └── time_tracking_usecase.py
│   ├── task_mcp/                         # MCPサーバーの第2入口
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── server.py
│   │   └── tracking.py
│   └── task_web/                         # ローカル Web GUI の第3入口
│       ├── __init__.py
│       ├── __main__.py
│       ├── server.py                     # Starlette アプリの組み立てと uvicorn 起動
│       ├── api.py                        # JSON エンドポイント（読み取りと1件ずつの書き込み）
│       ├── csrf.py                       # 書き込みの出自の検査
│       ├── versions.py                   # If-Match による版の照合
│       ├── serializers.py                # モデル → dict（派生値の付与）
│       ├── watcher.py                    # 監視対象の mtime からリビジョンを作る
│       ├── events.py                     # SSE
│       └── static/                       # 同梱した React + 自前 JS
│           ├── index.html
│           ├── app.css
│           ├── vendor/                   # react / react-dom / htm（由来は README.md）
│           └── js/
├── tests/
│   ├── test_*.py                         # プロダクト機能のテスト
│   ├── adapters/                         # ハーネス受け入れ契約
│   ├── automation/                       # 任意ワークフローの構造
│   ├── hooks/                            # 非強制フック
│   ├── lint/                             # steering・外部自動化規律
│   ├── procedures/                       # SDD手順の不変条件
│   └── scripts/                          # 品質スクリプトの単体テスト
├── docs/
│   ├── product-requirements.md
│   ├── functional-design.md
│   ├── architecture.md
│   ├── repository-structure.md
│   ├── development-guidelines.md
│   ├── glossary.md
│   ├── migration-from-ts.md
│   ├── harness-guide.md
│   ├── external-automation-policy.md
│   ├── ideas/                             # 下書き・調査・構想
│   └── procedures/                        # SDD手順とテンプレート
├── scripts/
│   ├── local_quality_gate.py
│   ├── steering_state.py
│   ├── steering_lint.py
│   ├── metered_automation_lint.py
│   ├── metered_automation_policy.json
│   └── check_pr_file_overlap.py
├── reports/                               # 適応度などの計測成果物
├── .steering/                             # 作業単位の要求・設計・進捗履歴
├── .claude/ + CLAUDE.md                   # Claude Codeアダプタ
├── .agents/ + .codex/                     # Codexスキル・エージェント定義
├── .kiro/                                 # Kiroアダプタ
├── .github/                               # PRテンプレート・任意手動ワークフロー
├── .devcontainer/                         # 任意のコンテナ開発環境
├── .mcp.json.example                      # MCP設定例
├── .gitignore                              # 生成物・キャッシュの追跡除外
├── AGENTS.md                              # SDDプロセスのハーネス中立な正典
├── pyproject.toml                         # パッケージ・ツール設定
├── uv.lock                                # 依存関係ロック
└── README.md                              # 利用者向けマニュアル
```

`src/task_cli/` と `src/task_mcp/` と `src/task_web/` はいずれも `pyproject.toml` のwheel対象である。コマンド入口はそれぞれ `task-py` / `task-mcp` / `task-web` として登録する（`task-py web` からも起動できる）。`packages` 指定は拡張子でフィルタしないため、`task_web/static/` の `.html` / `.css` / `.js` もそのまま同梱される（`tests/test_web_server.py::TestWheelContents` が実ビルドで検証する）。

---

## アプリケーションパッケージ

### `src/task_cli/cli/` — CLI入口

**責務**: typerによる入力受付、引数の変換、結果の表示、依存関係の組み立て。共有すべきビジネス判断は持たない。

| ファイル | 責務 |
|---|---|
| `main.py` | typerアプリを定義し、コマンドとサブアプリを登録する |
| `deps.py` | storage、service、usecaseを本番用に組み立てる |
| `renderer.py` | richによる一覧・詳細・成功・エラー表示 |
| `editor.py` | `click.edit()` を使うエディタ連携と例外変換 |
| `shell.py` | prompt-toolkitによる対話シェル |
| `commands/*.py` | コマンド引数を共有層の呼び出しへ変換する |

新しいコマンドは `commands/<command>.py` に置き、`main.py` へ登録する。ドメイン判断はusecaseまたはserviceへ置く。依存生成は `deps.py` を優先する。

現状、プロジェクト一覧など一部の管理・表示処理と対話シェルはstorageを直接組み立てている。新規コードで直接依存を増やす場合は、表示のための単純な読み取り・composition rootとして妥当かを確認し、入口間で共有する判断はusecaseへ移す。

### `src/task_mcp/` — MCP入口

**責務**: FastMCPツールの公開、MCP向け入出力への変換、呼び出し観測。

| ファイル | 責務 |
|---|---|
| `__main__.py` | stdio transportでMCPサーバーを起動する |
| `server.py` | MCPツールを定義し、共有usecase・serviceを呼び出す |
| `tracking.py` | ツール呼び出しを `~/.task-py/mcp_calls.jsonl` へ記録・集計する |

MCPはCLIコマンドや `renderer.py` を経由せず、共有層を直接呼ぶ第2の入口である。ただし、本番依存の組み立てには現状 `task_cli/cli/deps.py` を再利用している。この依存とCLI表示への依存を区別し、MCP固有の文字列変換を共有層へ逆流させない。

### `src/task_web/` — Web入口

**責務**: HTTPリクエストを共有層の呼び出しへ変換し、結果をJSONで返す。ブラウザ向けの静的ファイルを配信する。読み取りと、1件ずつの書き込み（一括操作と undo は持たない）。

| ファイル | 責務 |
|---|---|
| `__main__.py` | uvicornでサーバーを起動する |
| `server.py` | Starletteアプリの組み立て（ルーティング・`Host`検証・静的配信）と起動 |
| `api.py` | JSONエンドポイント。`AppError` をクラスごとにHTTPの状態コードへ写す |
| `csrf.py` | 書き込みの出自の検査（JSON必須・`Sec-Fetch-Site`・`Origin`） |
| `versions.py` | `If-Match` の解釈と、いま保存されている版との照合 |
| `serializers.py` | pydanticモデル → dict。`model_dump()` に出ない派生値をここで足す |
| `watcher.py` | 監視対象ファイルの mtime とサイズからリビジョン値を作る |
| `events.py` | リビジョンの変化をSSEで流す |
| `static/` | 同梱したReact・htmと自前のESモジュール。ビルド工程を持たない |

MCPと同じく、CLIコマンドや `renderer.py` を経由せず共有層を直接呼ぶ入口である。本番依存の組み立てには `task_cli/cli/deps.py` を再利用する。

**読み取りは本当に読み取りだけにする**: `GET` の中で何を呼ぶかは別の問題で、`DailyService.list_today()` は既定で今日のログを書き足すため `ensure=False` を渡す。**書き込みは出自と版を検査する**: `csrf.py` と `versions.py` を通り、照合から書き込みまでを `TaskCrudUseCase.guarded()` の1つの排他区間で行う。

### `src/task_cli/models/` — データモデル

**責務**: pydanticによるエンティティ、列挙型、永続化データの検証。

| ファイル | 主な型 |
|---|---|
| `task.py` | `TaskStatus`, `Priority`, `Task`, `ProjectEntry`, `GlobalConfig` |
| `daily.py` | `Routine`, `DailyLogEntry`, `DailyLog` |
| `time.py` | `WorkSession`, `TimerKind`, `TimerState`, `TimerFile` |

`task.py` は `WorkSession` を使うため `time.py` に依存する。循環を避けるため、`time.py` から `task.py` へは依存しない。モデルはservice、storage、usecase、入口へ依存しない。

### `src/task_cli/services/` — ドメインサービス

**責務**: 1つのドメインに閉じたビジネスロジック。

| ファイル | 責務 |
|---|---|
| `task_manager.py` | タスクCRUD、検索、並び替え、状態遷移、作業セッション追記 |
| `global_config_service.py` | グローバル設定とアクティブプロジェクトの操作 |
| `project_service.py` | プロジェクトの作成・削除・改名 |
| `daily_service.py` | ルーティーンと日別達成ログの操作 |
| `timer_service.py` | タイマー状態遷移と時刻計算 |

serviceはmodel、必要なstorage、パッケージ直下の共有基盤モジュールへ依存できるが、CLI・MCP・usecaseへ依存しない。

### `src/task_cli/storage/` — 永続化

**責務**: `~/.task-py/` 配下のYAMLファイルの読み書きと、形式ごとの復元方針。

| ファイル | 保存対象 |
|---|---|
| `atomic.py` | 保存対象を持たない。不可分な書き込みとファイルロックの共通機構 |
| `file_storage.py` | Inbox・プロジェクト別の `tasks.yaml` |
| `global_config_storage.py` | `config.yaml` |
| `routine_storage.py` | `daily/routines.yaml` |
| `daily_log_storage.py` | `daily/log.yaml` |
| `timer_storage.py` | `timer.yaml` |

`atomic.py` 以外の5クラスはいずれも `write_atomic()` で書き、`transaction()` を
公開する。`transaction()` は `load()` → 変更 → `save()` を覆う排他区間である。
storageは境界の**提供**だけを担い、どこを境界にするかはservice層が決める。ただし
複数ストレージに跨る操作（`move`）だけは、それを調整するusecase層が
`atomic.locked()` を直接使って1つの区間にまとめる。

storageはmodel、PyYAML、Python標準ライブラリへ依存できる。service、usecase、CLI、MCPへは依存しない。

### `src/task_cli/usecases/` — アプリケーションユースケース

**責務**: 複数のservice・storageを調整し、CLIとMCPで同じドメイン挙動を使えるようにする。

| ファイル | 責務 |
|---|---|
| `project_target.py` | 操作対象プロジェクトの語彙（`ACTIVE_PROJECT` / `ProjectTarget`） |
| `task_crud_usecase.py` | 対象プロジェクトのstorage解決とタスク操作、タイマー後始末 |
| `time_tracking_usecase.py` | タイマーとタスクの接続、作業時間記録、移動時の追従 |

操作対象のプロジェクトは呼び出し側が `project=` で明示できる。既定値の
`ACTIVE_PROJECT` はグローバル設定のアクティブプロジェクトに追従し、CLIとMCPは
これを使う。`None` は「未指定」ではなく **Inbox** を指すため、両者を型で区別
している（`ProjectTarget = str | None | ActiveProject`）。

usecaseはmodel、service、storage、共有基盤モジュールと別のusecaseへ依存できる。入口固有の表示やプロンプトは持たない。

### パッケージ直下の共有基盤モジュール

- `exceptions.py`: 入口間で共有する `AppError` と、その用途別のサブクラス（`NotFoundError`=見つからない・`StateConflictError`=いまの状態ではできない）。値の不正は `services/task_manager.py` の `InvalidTaskData`
- `duration.py`: CLIとMCPで共有する時間文字列のパース・整形。`exceptions.py` に依存する

小さく安定し、アプリケーションレイヤーに属さない共通要素だけを置く。汎用化を理由にビジネスロジックを直下へ逃がさない。

---

## 依存関係のルール

次の図は代表的な処理経路を示す。入口は用途に応じてservice、storage、model、共有基盤モジュールも直接利用する。

```text
task-py (cli/main.py → cli/commands/) ──┐
task-mcp (task_mcp/server.py) ──────────┤──→ usecases/ ──→ services/ ──→ storage/
task-web (task_web/server.py) ──────────┤          │             │             │
                                        │          └──────────→ models/ ←──────┘
3入口すべて ────────────────────────────┴──→ cli/deps.py（本番依存の組み立て）

3入口 ──→ service / models / task_cli直下の共有基盤モジュール
```

**許可する方向**:

- CLI・MCP・Web → usecase / service / model / 共有基盤モジュール
- CLI・MCPのcomposition rootと単純表示用の読み取り → storage（**Webは storage へ直接依存しない**。監視対象のパスは service のプロパティと、usecase 層の `resolve_storage_path()` 経由で取る）
- usecase → service / storage / model / 共有基盤モジュール / 別usecase
- service → storage / model / 共有基盤モジュール
- storage → model / PyYAML / Python標準ライブラリ
- `models/task.py` → `models/time.py`
- `duration.py` → `exceptions.py`

**禁止する方向**:

- model → service / storage / usecase / CLI / MCP / Web
- storage → service / usecase / CLI / MCP / Web
- service → usecase / CLI / MCP / Web
- usecase → CLI / MCP / Web
- MCP・Web → CLIコマンド / renderer / editor / shell
- Web → storage（直接）

`task_mcp/server.py` と `task_web/api.py` から `task_cli/cli/deps.py` を呼ぶのは現行のcomposition root再利用であり、CLIプレゼンテーションへの依存ではない。**入口が3つになった**ため、composition rootを `task_cli/cli/` の下に置き続けるかは近いうちに再検討する価値がある。

---

## テスト構造

pytestの `tmp_path` などで外部状態を隔離し、利用者の `~/.task-py/` を読み書きしない。テスト件数は機能追加で変わるため、本書では固定しない。

| 配置 | 責務 |
|---|---|
| `tests/test_*.py` | 既存の CLI、MCP、モデル、サービス、ストレージ、ユースケースのテスト |
| `tests/adapters/` | Stop フックが配布されていないことを確認する構造テスト |
| `tests/automation/` | GitHub Actionsが任意手動ミラーであること |
| `tests/hooks/` | Claude Codeの非強制tasklistリマインド |
| `tests/lint/` | steering状態・履歴、外部有料自動化、作業ツリー除外 |
| `tests/procedures/` | 展開・開発手順、ガードの契約、プロダクト文書との整合 |
| `tests/scripts/` | ローカル品質ゲートとPRファイル重複検査 |

アプリの新規テストの配置は `AGENTS.md` の「アプリのテストの置き場」を参照する。SDD ハーネスや品質機構のテストは対応する分類ディレクトリへ置く。

---

## SDD・品質保証・ハーネス

### `.steering/`

作業単位の履歴を `.steering/YYYYMMDD-<task-name>/` に保存し、適応度計測の基礎データとして Git で追跡する。

- 作成するファイル: `requirements.md`, `design.md`, `tasklist.md`
- G3実機受け入れが必要な場合: `acceptance-record.md` を追加する

作業状態とファイル要件は `docs/procedures/steering.md` を参照。旧形式の18件には `scripts/steering_lint.py` の限定列挙による互換措置がある。対象外の履歴には現行規則を適用する。

### `scripts/`

| ファイル | 責務 |
|---|---|
| `local_quality_gate.py` | pytest、ruff、型検査、各lintを固定順で実行する単一ゲート |
| `steering_state.py` | `active / paused / complete` の状態遷移 |
| `steering_lint.py` | steeringの必須ファイル、Issue URL、状態、振り返りを検査 |
| `metered_automation_lint.py` | 禁止する外部有料自動化の再混入を検査 |
| `harness_checksum_lint.py` | 配布物とのハーネスゾーンの同一性を検査 |
| `metered_automation_policy.json` | 検査シグネチャと対象範囲 |
| `check_pr_file_overlap.py` | 複数PRの変更ファイル集合が重なるかを検査 |

### ハーネスアダプタ

| ハーネス | 配置 | 役割 |
|---|---|---|
| Claude Code | `CLAUDE.md`, `.claude/` | コマンド、スキル、エージェント、非強制フック、権限 |
| Codex | `.agents/skills/`, `.codex/` | スキル、エージェント、Codex固有の利用案内 |
| Kiro | `.kiro/` | IDE / CLI向けスキルとエージェント |

成果物の形式と状態遷移は `AGENTS.md` と `docs/procedures/` が共通化し、アダプタはハーネス固有の入口だけを追加する。

---

## ファイル配置規則

| 成果物 | 配置 | 命名例 |
|---|---|---|
| CLIコマンド | `src/task_cli/cli/commands/` | `schedule.py` |
| CLI表示・入力補助 | `src/task_cli/cli/` | `renderer.py`, `editor.py` |
| MCPツール | `src/task_mcp/server.py` | `server.py` 内の `@mcp.tool()` |
| MCP観測補助 | `src/task_mcp/` | `tracking.py` |
| Webエンドポイント | `src/task_web/api.py` | `api.py` 内の `Route(...)` |
| ブラウザ向け静的ファイル | `src/task_web/static/` | `js/main.js` |
| ドメインモデル | `src/task_cli/models/` | `time.py` |
| ドメインサービス | `src/task_cli/services/` | `timer_service.py` |
| 永続化 | `src/task_cli/storage/` | `timer_storage.py` |
| 複数層の調整 | `src/task_cli/usecases/` | `time_tracking_usecase.py` |
| CLI・MCP共通の小さな基盤モジュール | `src/task_cli/` | `exceptions.py`, `duration.py` |
| 既存のプロダクトテスト | `tests/` | `test_timer_service.py` |
| SDD・品質機構のテスト | `tests/<分類>/` | `lint/test_steering_state.py` |
| 永続ドキュメント | `docs/` | `architecture.md` |
| 作業単位の記録 | `.steering/YYYYMMDD-<task-name>/` | `tasklist.md` |

新しいレイヤー、入口、出荷対象パッケージを追加した場合は本書を更新する。既存分類内のテストケースやfixtureが増減しただけの場合は更新しない。

規模が拡大した場合は、次を分割判断の目安にする。

- MCPツール群で依存関係や変更理由が分かれたら、`server.py` をドメイン単位へ分割する
- 入口が3種類以上になったら、composition rootを `cli/deps.py` から共有配置へ移す
- 独自のmodel、storage、状態遷移を持つ機能は、既存serviceへ詰め込まず新しいドメインとして分ける

---

## 主要な設定・規範ファイル

| ファイル | 役割 |
|---|---|
| `AGENTS.md` | SDDプロセスとハーネス運用の中立な正典 |
| `pyproject.toml` | パッケージ、依存関係、CLI・MCP entry point、開発ツール設定 |
| `uv.lock` | 解決済み依存関係の再現 |
| `.python-version` | 開発環境で uv が選ぶ Python の版 |
| `.platform-harness-source.json` | 同期元の出所とハーネスゾーンのチェックサム |
| `.github/pull_request_template.md` | PRに記録する検証・受け入れ項目 |
| `.github/workflows/local-quality-gate.yml` | 自動起動しない任意の品質ゲートミラー |
| `.mcp.json.example` | TaskCLI MCPサーバーの設定例 |
| `.gitignore` | 仮想環境、キャッシュ、生成物などの追跡除外 |
| `.claude/.gitignore` | Claude のローカル設定、フック状態、入れ子の作業ツリーの追跡除外 |
| `.devcontainer/devcontainer.json` | 任意のコンテナ開発環境 |
| `docs/external-automation-policy.md` | ローカル品質ゲートと外部自動化の境界 |
| `README.md` | 利用者向けインストール・操作方法 |

除外規則はルートの `.gitignore` と `.claude/.gitignore` を参照する。利用者のタスクデータはリポジトリ外の `~/.task-py/` に保存する。
