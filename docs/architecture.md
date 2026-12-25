# 技術仕様書 (Architecture Design Document)

## テクノロジースタック

### 言語・ランタイム

| 技術 | バージョン |
|------|-----------|
| Python | 3.12 以上 |
| uv | 0.11 以上 |

開発用の Python は `.python-version` で 3.12 を指定する。パッケージの互換範囲は `pyproject.toml` の `requires-python` を参照。

**選定理由**:

- **Python 3.12** — 型ヒントの表現力が高く（`X | Y` 構文、`TypeAlias` 等）、pydantic との親和性に優れる。
- **uv** — Rust 製の高速パッケージマネージャー。`uv sync` 1コマンドで仮想環境の作成から依存インストールまで完結。`uv.lock` で再現性を保証。

---

### フレームワーク・ライブラリ（本番依存）

| 技術 | バージョン | 用途 | TypeScript版相当 |
|------|-----------|------|-----------------|
| typer | latest | CLI フレームワーク | commander.js |
| pydantic | latest | データモデル・バリデーション | TypeScript 型定義 |
| pyyaml | latest | YAML 読み書き | js-yaml |
| rich | latest | カラー出力・テーブル表示 | chalk + cli-table3 |
| prompt-toolkit | latest | インタラクティブシェル | inquirer |
| mcp[cli] | >=1,<2 | MCP サーバー | — |
| starlette | latest | ローカル Web GUI の HTTP 層 | — |
| uvicorn | latest | ASGI サーバー | — |
| sse-starlette | latest | Server-Sent Events | — |

`starlette` / `uvicorn` / `sse-starlette` は `mcp[cli]` が transitive で導入するため
**追加インストールは発生しない**。それでも明示宣言しているのは、直接 import している
以上、上流が依存を落としたときに黙って壊れるのを避けるためである。

`task_mcp` は MCP Python SDK 1.x の `FastMCP` API を使用する。2.x ではこのAPIが
`MCPServer`へ変更されたため、配布パッケージの依存も `<2` に制約し、`uv tool install` が
互換性のないメジャーバージョンを解決して起動時に失敗することを防ぐ。

**ブラウザ側（同梱・Python の依存ではない）**

| 技術 | バージョン | 用途 |
|------|-----------|------|
| React / react-dom | 18.3.1（UMD） | 画面の描画 |
| htm | 3.1.1 | JSX の代わりのタグ付きテンプレートリテラル |

`src/task_web/static/vendor/` に同梱する（由来と SHA-256 は同ディレクトリの `README.md`）。
**node / npm を導入せず、ビルド工程を持たない。** 実行時に CDN も読まないため、
オフラインでも動き、起動のたびに外部へ通信することもない。

### 開発ツール

| 技術 | バージョン | 用途 | TypeScript版相当 |
|------|-----------|------|-----------------|
| pytest | latest | テストフレームワーク | vitest |
| pytest-cov | latest | カバレッジ計測 | vitest --coverage |
| basedpyright | latest | 静的型チェック | tsc |

任意の devcontainer ではセットアップ時に AWS CLI v2 を手動導入する設定を使い、ホストの Obsidian リポジトリをマウントする。設定は `.devcontainer/` を参照。

---

## アーキテクチャパターン

### Clean Architecture

TypeScript版と同じ4層構造を採用する。依存は外→内の一方向のみ。

```
┌───────────────────────────────┐
│   CLI レイヤー                 │ ← 入力受付・バリデーション・結果表示
│   src/task_cli/cli/           │   typer + rich (Renderer)
│   （Interface Adapter）        │
├───────────────────────────────┤
│   ユースケース層                │ ← 複数サービスの調整・ストレージパス解決
│   src/task_cli/usecases/      │
│   （Application Service）      │
├───────────────────────────────┤
│   サービスレイヤー               │ ← 個別ドメインロジック
│   src/task_cli/services/      │   TaskManager / GlobalConfigService
│   （Domain Service）           │
├───────────────────────────────┤
│   ストレージレイヤー             │ ← YAML ファイルへの読み書き
│   src/task_cli/storage/       │   FileStorage / GlobalConfigStorage
│   （Infrastructure）           │
└───────────────────────────────┘
         ↓ 外部依存
┌──────────────────┐
│ ~/.task-py/ (FS)    │
└──────────────────┘
```

### データモデル（pydantic）

TypeScript の型定義を pydantic `BaseModel` で表現。バリデーションをモデル層に集約する。

```python
# TypeScript版
type TaskStatus = 'open' | 'in_progress' | 'completed' | 'archived';

# Python版
class TaskStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ARCHIVED = "archived"
```

---

## プロセス構成

`~/.task-py/` を読み書きする入口が3つある。いずれも同じ `usecases/` と `services/` を呼び、
状態をメモリに溜めない。

| 入口 | 起動 | 通信 | 書き込み |
|---|---|---|---|
| `task_cli` | `task-py` | 端末 | する |
| `task_mcp` | `task-mcp` | stdio（Claude から） | する |
| `task_web` | `task-py web` / `task-web` | HTTP（ブラウザから、127.0.0.1 のみ） | する（v1.5 から。1件ずつ） |

3つは同時に動きうる。整合性は「アトミックな置き換え」と「排他区間」（後述）で保つ。
Web GUI は開いたまま放置されるため、`~/.task-py/` の mtime からリビジョン値を作り、
変化を SSE でブラウザへ知らせる。**差分は送らず「変わった」とだけ伝える**（差分同期は
表示状態をサーバ側にも持つことになり、「真実は YAML」という原則を壊す）。

### Web GUI の待ち受けと防御

| 性質 | 決定 | 理由 |
|---|---|---|
| 待ち受け | IPv4 の `127.0.0.1` のみ。`--host` は用意しない | 認証を持たない。CSRF 防御の `Origin` 許可リストもループバックの名前に限っているので、外から届くアドレスに bind すると自分自身の画面が拒否される |
| `Host` ヘッダ | `TrustedHostMiddleware` で検証する | ループバックに bind するだけでは DNS リバインディングを防げない。利用者が開いた別のサイトが自分のドメインを 127.0.0.1 に解決させれば到達する |
| CORS | 設定しない | ブラウザ既定の同一オリジン制限に任せる。`Access-Control-Allow-Origin` を出さないので別オリジンのページは応答を読めない |
| 読み取り | ディスクへ書く経路を呼ばない | `GET` の中で何を呼ぶかは別の問題。`DailyService.list_today()` の既定は今日のログを書き足すので `ensure=False` を渡す |
| 書き込み（出自） | JSON 必須（415）→ `Sec-Fetch-Site`（403）→ `Origin`（403）の3層 | **`Host` 検証は CSRF には効かない**（攻撃者のページからの POST でも `Host` は正しい）。クロスオリジンの JSON はブラウザがプリフライトを投げ、`OPTIONS` を登録していないので 405 になり本番のリクエストは飛ばない。出自ヘッダ（`Sec-Fetch-Site` / `Origin`）が無い相手（curl・テスト）は通す。`Content-Type: application/json` は curl にも必須攻撃者はブラウザ越しにしか来られず、ブラウザは必ず送る |
| 書き込み（競合） | `If-Match` に見ていた `updated_at` を載せ、**照合から書き込みまでを1つの排他区間で**行う | 別々の区間だと、その隙間で他プロセスが書いたものを黙って上書きする（実際に段3で見つかった穴）。省略は 428 で、上書きを既定にしない |
| 書き込み（実行） | 本文だけをイベントループ上で読み、ドメイン処理は `run_in_threadpool` へ | 同期の YAML 読み込みと `flock` 待ちがループを塞ぐと、他のリクエストと開いている SSE が止まる |
| 外部通信 | しない | JavaScript のライブラリはリポジトリに同梱する。起動しても画面を開いても外へ出ていかない |
| 静的ファイル | `Cache-Control: no-cache` | 付けないと、利用者が更新してもブラウザが古い JavaScript を実行し続ける |

---

## データ永続化戦略

### ストレージ方式

| データ種別 | パス | フォーマット |
|-----------|------|------------|
| グローバル設定 | `~/.task-py/config.yaml` | YAML オブジェクト |
| タスクデータ（プロジェクト） | `~/.task-py/projects/<name>/tasks.yaml` | YAML 配列 |
| タスクデータ（Inbox） | `~/.task-py/inbox/tasks.yaml` | YAML 配列 |
| ルーティーン定義 | `~/.task-py/daily/routines.yaml` | YAML 配列 |
| 日別達成ログ（直近30日） | `~/.task-py/daily/log.yaml` | YAML 配列 |
| 実行中タイマー | `~/.task-py/timer.yaml` | YAML オブジェクト |

作業時間の実績（作業セッション）は独立したファイルを持たず、`Task.work_sessions` として `tasks.yaml` に内包する。タスク ID はストレージローカルであり `move` のたびに採番し直されるため、外部ファイルに `(project, task_id)` で持つと move / プロジェクト改名 / 削除のすべてに整合処理が必要になる。タスク自身に持たせればその義務がなくなる。

**プロセス間で共有される状態**: `timer.yaml` は「今どのタイマーが動いているか」というプロジェクト横断の唯一の答えを保持する。残り時間・経過時間は保存された開始時刻から都度導出し、カウントダウンの値を変数として持たない。この設計により、CLI・MCP サーバー・ローカル Web GUI がそれぞれ別プロセスであっても同じ状態を読める。プロセスの生死はタイマーの有効性の判定に使わない（PID は再利用されるため信用できない）。

※ TypeScript版は JSON だが、Python版は YAML を採用（pyyaml が標準的なため）。

### 書き込み戦略（不可分な置き換え）

すべての YAML は `storage/atomic.py` の `write_atomic()` を通して書く:

1. **同じディレクトリ**の一時ファイルへ書き出す
2. `flush()` → `os.fsync()` で中身を永続化する
3. `os.replace()` で本体と差し替える
4. 親ディレクトリを `fsync()` して、差し替え自体を永続化する

読み手が観測するのは常に「差し替え前の完全な内容」か「差し替え後の完全な内容」の
どちらかであり、書きかけのファイルは存在しない。書き込みが途中で失敗しても本体は
一切変更されない（従来の `open(path, "w")` は開いた時点でファイルを 0 バイトへ
切り詰めるため、ここで落ちるとデータが失われた）。

一時ファイルを同じディレクトリに作るのは、`os.replace()` が不可分なのは同一
ファイルシステム内だけで、`/tmp` を経由するとその保証が消えるためである。

### バックアップ戦略

`FileStorage.save()`（`tasks.yaml`）だけが `.bak` を持つ:

1. 既存ファイルを `tasks.yaml.bak` にコピー
2. 上記の書き込み戦略で `tasks.yaml` を差し替え
3. 成功したら `.bak` を削除（失敗したら `.bak` を元のパスに移動して復元）

不可分な置き換えを入れた以上、書き込み失敗時の復元は**実質的に何もしない**
（本体は既に無変更のため、`.bak` を戻しても同じ内容を上書きするだけである）。
それでも経路を残しているのは、`.bak` の意味論（書き込み前に作り、成功したら消す）を
利用者から見て変えないためである。

### 排他制御

各ストレージは `transaction()` を公開する。`<対象ファイル>.lock` に対する
`fcntl.flock(LOCK_EX)` で、**`load()` → 変更 → `save()` の全体**を覆う。

`save()` だけを守ってもロストアップデートは防げない。2つのプロセスが同じ時点の
内容を読み、あとから保存したほうが「自分が読んだ時点の一覧全体」を書き戻すため、
もう一方の変更が丸ごと消えるからである。

**照合してから書く操作**（Web の編集・状態変更・削除・移動）は、`TaskCrudUseCase.guarded()` が照合から書き込みまでを1つの区間にする。別々の区間にすると、その隙間で他プロセスが書いたものを黙って上書きする。

排他区間の境界を決めるのは、単一ストレージの操作ではservice層
（`TaskManager` / `ProjectService` / `DailyService` / `TimerService`）、複数の
ストレージに跨る操作ではそれを調整するusecase層である（`move` は移動元と移動先の
2ファイルを1つの区間で握るため、`TaskCrudUseCase` が `locked()` を直接使う）。
いずれの場合もstorageは境界の提供だけを担う。

| 性質 | 決定 | 理由 |
|---|---|---|
| ロック対象 | 本体ではなく `<path>.lock` | `os.replace()` で inode が入れ替わると、本体に付けたロックが別のファイルに付いてしまう |
| 残骸の後始末 | **しない** | プロセスが死ねば OS が `flock` を解放する。`.lock` ファイルは残るが中身は空で無害。タイマーで PID を信用しないと決めたのと同じ理由で、プロセスの生死を判定に使わない |
| 再入 | 同一プロセス内では許可 | `move_task` は2ストレージを跨いだ区間を開き、その内側で `save()` が同じロックを取りに行く。`flock` は同一プロセスでも別 fd なら待つため、許さないと自己デッドロックする |
| 複数パスの取得順 | 正規化してソート順 | `move` を A→B と B→A で同時に走らせたときのデッドロックを防ぐ |
| 入れ子の向き | `timer.yaml` → `tasks.yaml` | `stop` はタイマーを読んでから作業セッションをタスク側へ書く。**逆向きは作らない**。Web の `TaskCrudUseCase.guarded()` は、内側で `done` / `archive` / `delete` / `move` がタイマーを触るため、**タスク側のロックより先にタイマーのロックを取る**。順序が逆だと `time stop` と同時に走ったときデッドロックする（ロックにタイムアウトは無いので永久にハングする。実際に再現した） |
| タイムアウト | 設けない | 単一利用者のローカル操作は数ミリ秒で終わる |
| `fcntl` の無い環境 | ロックなしに縮退 | 現行と同じ強度であり後退しない |

**残る窓**: `project rename` は `config.yaml` のロックの内側でディレクトリ移動まで
行うが、移動対象の `tasks.yaml` 自体のロックは取らない。改名の最中に別プロセスが
旧名のプロジェクトへ書き込むと、その書き込みは移動後の旧ディレクトリに取り残される。
閉じるにはプロジェクト単位の上位ロックが要り、単一利用者の想定に対して機構が重い。

### ファイルパーミッション

| パス | パーミッション |
|-----|-------------|
| `~/.task-py/` および配下ディレクトリ | `700`（オーナーのみアクセス可） |
| `tasks.yaml`, `config.yaml` 等（新規作成時） | `600` |
| 既存ファイルの置き換え | 元のパーミッションを引き継ぐ |
| `<対象ファイル>.lock` | `600` |

新規作成が `600` なのは、一時ファイル（`tempfile.mkstemp` 由来）のパーミッションを
そのまま使うためである。umask を読むには `os.umask()` で一度書き換えて戻す必要が
あり、スレッドを持つローカル Web サーバーでは競合する。`600` は従来の `644` より
狭く、親ディレクトリが `700` である以上、単一利用者の運用に影響しない。

---

## パフォーマンス要件

| 操作 | 目標時間 |
|------|---------|
| ローカル操作全般（add / list / show 等） | 100ms 以内 |
| `task-py list`（1,000 件） | 1 秒以内 |

---

## テスト戦略

### ユニットテスト（pytest）

- **対象**: `models/`（バリデーション・ステータス遷移）、`storage/`（読み書き・バックアップ）、`services/`（CRUD・ステータス遷移・検索）、`usecases/`（ライフサイクル・エラーケース）
- **方針**: `tmp_path` フィクスチャで実ファイルシステムを使用。ストレージモックは最小限。
- **カバレッジ目標**: 全体 80% 以上

### テスト実行

```bash
uv run pytest                    # 全テスト
uv run pytest --cov=src          # カバレッジ付き
uv run ruff check .              # リント
uv run basedpyright              # 型チェック
```

---

## セキュリティ

- `~/.task-py/` ディレクトリに `chmod 700` を設定し、オーナーのみアクセス可能にする
- GitHub Token 等の機密情報は将来 `~/.task-py/projects/<name>/config.yaml` に保存（P1）。ファイルパーミッション `600` を設定予定
- ローカル Web GUI は IPv4 の `127.0.0.1` にのみ待ち受け、`Host` ヘッダを検証する。認証を持たないため、外部から届くアドレスへ bind する手段（`--host`）を用意しない。詳細は「プロセス構成」の表を参照
