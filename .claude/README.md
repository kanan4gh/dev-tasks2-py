# .claude/ ディレクトリ ガイド

このディレクトリはClaude Codeのカスタマイズファイル一式です。ハーネスエンジニア（Claude Code環境の設定・拡張を行う人）向けのリファレンスです。

## ディレクトリ構成

```
.claude/
├── README.md              # このファイル
├── settings.json          # Claude Code設定（パーミッション・非強制フック登録）
├── hooks/                 # 非強制リマインド
│   ├── remind_tasklist_update.py    # PostToolUseフック
│   └── state/             # 揮発状態（Git管理外）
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

パーミッション(スキル8つ+検証系・読み取り系コマンドのallow)と非強制PostToolUseフックを登録している。Stopフックは登録しない。

**設計方針**: `defaultMode` は設定しない(通常モード)。「読み取り・検証=自動 / 書き込み・外部操作=都度確認」の境界で allow リストを構成する。完全自動実行フロー(`/add-feature`)と bypassPermissions の組み合わせはガードレールゼロになるため採用しない。allow の追加は `/fewer-permission-prompts` による実績ベースで行う。

### 設定の意味

| 項目 | 値 | 説明 |
|------|----|------|
| `permissions.allow` | スキル8つ | ドキュメント作成6+steering+distillは確認なしに実行される |
| `permissions.allow` | `uv run pytest*` 等の検証系、`git status/diff/log` の読み取り系 | 副作用のないコマンドのみ自動実行 |
| `hooks.PostToolUse` | remind_tasklist_update.py | Edit/Writeが5回続いてもtasklist.mdが更新されない場合にリマインドを注入(非強制) |

### フック（hooks/）

編集中のtasklist更新忘れを減らす非強制の補助層。状態と完了規律の正は`scripts/steering_state.py`と`scripts/steering_lint.py`にある。

- フックの追加は「スクリプト+テスト(`tests/hooks/`)+settings.json登録」の3点セットで行う
- テストは `uv run pytest` で実行する
- Stopイベントへは登録しない。応答終了は状態変更や完了判定の契機ではない
- 初回trust、承認UI、応答の終了非ブロック確認は`docs/procedures/harness-acceptance.md`に従う

**実行環境の前提**:

- フックは`uv`を経由せず、`PATH`上の`python3`で直接起動する。macOS標準のPython 3.9が使われることもあるため、標準ライブラリだけを使い、Python 3.9以上で動くように書く(`from __future__ import annotations`を必ず付ける)。ハーネスの開発に使うPython 3.12とは別の条件である
- フックの不具合で作業を止めない(fail-open)。処理中の例外は握りつぶし、終了コード0で終える。ただし、構文エラーやimport時のエラーは、`main()`の例外処理より前に起きるため防げない。`tests/hooks/`は、すべてのフックについて3.9の構文とfuture importを静的に調べるが、新しい書き方のf-stringや3.10以降の標準ライブラリなどは検出できない。`remind_tasklist_update.py`は実際に起動して確かめる(使える環境では`/usr/bin/python3`でも)。フックを足すときは、3.9で起動するテストも足す

**対象のステアリング**(`remind_tasklist_update.py`):

- 「最新のステアリング」の選択と未完了の判定は、フック自身と同じチェックアウトの`scripts/steering_lint.py`(`select_latest_steering`)に委ねる。規則の説明は`docs/procedures/steering.md`の「最新のステアリング」の選択にある。そのため`scripts/steering_lint.py`も、フックと同じく標準ライブラリだけを使い、Python 3.9以上で動くように書く(`tests/hooks/`が3.9の構文を静的に調べる)。読み込めないときは、fail-openでリマインドを出さない

**対象の作業ツリー**(`remind_tasklist_update.py`):

- `CLAUDE_PROJECT_DIR`はworktreeに入っても起動元のままで、実行されるスクリプトも起動元のものである。そのためこの値(なければ現在のディレクトリ)は起動元のリポジトリを特定するためだけに使い、編集したファイルの場所から、同じリポジトリの最も近い作業ツリーを選ぶ
- 選んだ作業ツリーの`.steering/`と`.claude/hooks/state/`を使う。編集回数は作業ツリーごとに数える
- 別のリポジトリ(起動元の中にあるものを含む)のファイルや、どのリポジトリにも属さないファイルの編集では何もしない。submoduleのファイルは、gitのデータが起動元のリポジトリの`.git/modules/`(worktreeでは`.git/worktrees/<名前>/modules/`)にある場合だけ、それを含む作業ツリーの編集として扱う
- `.git`が不正なときや、その参照先がないとき(ホストで作ったworktreeをdevcontainerで開いた場合など)は、外側の作業ツリーを探さず、何もしない
- シンボリックリンク経由のファイルは、実際の場所で判定する
- 起動元に`.git`がないとき(git管理外、リポジトリのサブディレクトリからの起動など)は、起動元の配下のファイルだけを対象にし、起動元をルートとする

### settings.local.json について

個人環境のパーミッション設定（例: `gh issue *` の許可）は `settings.local.json` に記述します。このファイルは `.gitignore` で除外されているため、リポジトリにはコミットされません。

---

## コマンド（commands/）

スラッシュコマンドは `claude` セッション内で `/コマンド名` として呼び出します。

### `/setup-project`

**用途**: プロジェクト開始時に `docs/` 以下の6つの永続ドキュメントを対話的に作成する。

**実行タイミング**: このテンプレートから新しいリポジトリを作成した直後。

**動作フロー**（手順の正は `docs/procedures/setup-project.md`）:
1. 最新のmainから `feature/setup-project` ブランチを作成（Issue・ステアリングは作らない。AGENTS.mdの規約の例外）
2. `docs/ideas/` 内のファイルを読み込み、インプットとして利用。なければ対話で要求を聞き取る（プロジェクトの目的を含む）
3. `prd-writing` スキルで `docs/product-requirements.md` を作成し、**AskUserQuestionで承認確認**（承認/修正の選択式。PRDはスキップ不可）
4. 以降、`functional-design` → `architecture-design` → `repository-structure` → `development-guidelines` → `glossary-creation` の順に作成し、各ドキュメントごとにAskUserQuestionで承認確認（承認して次へ/修正を指示する/スキップ）。承認された文書ごとにコミットする
5. 承認済みドキュメントの誤りに気づいたら、編集する前に承認を求め、独立のコミットで訂正する
6. ローカル品質ゲートを実行し、ユーザーに確認してからpush・PR作成

**カスタマイズ方法**: `commands/setup-project.md` の「ステップ」を編集することで、作成するドキュメントの順序・内容を変更できます。

---

### `/add-feature <機能名>`

**用途**: 新機能を完全自動で実装する（ステアリングファイル作成 → 実装ループ → 検証 → 振り返り）。

**実行例**:
```
/add-feature ユーザー認証
```

**動作フロー**:
1. worktree+フィーチャーブランチを作成し作業を隔離（mainを汚さない機構的担保）
2. `.steering/YYYYMMDD-機能名/` ディレクトリを作成
3. ビルトイン `Explore` エージェントで既存パターンを調査
4. ビルトイン `Plan` エージェントの実装計画を下敷きに、`steering` スキル（計画モード）でステアリングファイル3点を生成
5. **計画をプランモードで提示し、ユーザー承認を得る**（このワークフロー唯一の承認ゲート）
6. 承認後、`tasklist.md` の**実装フェーズ**が完了するまで実装ループを自動実行（後続フェーズの先取りは禁止）
7. 4段検証を実行し、4段検証フェーズを消化（段1: pytest/ruff/basedpyright → 段2: 変更種別に応じた実挙動確認 → 段3: `/code-review` → 段4: `implementation-validator`＋手順書ステップ4の対象文書（スキルを含む）を変更した場合は `doc-reviewer` を並列起動。`doc-reviewer` は確認方法を「文書レビュー」とした受け入れ条件の合否も判定する）
8. `steering` スキル（振り返りモード）で振り返りとdocs更新を完了し、全チェックを`[x]`にして`steering_state.py finish`を実行
9. 最終品質ゲートを1回実行→コミット→push→PR作成→worktree後片付け（マージはユーザー判断）。ハーネスのアダプタ構成・権限・フックを変更した場合はステップ8-BのG3実機受け入れを挟む

**重要な設計思想**: **「計画は承認必須・実装は自動」**。承認ゲートは計画提示の1箇所だけです。`tasklist.md`のフェーズとステップの対応は [add-feature 手順のステップ4の5](../docs/procedures/add-feature.md#steering-phases)を参照してください。

**カスタマイズ方法**: ステップ6・段1の `uv run pytest` 等はハーネスの必須コマンドで、プロダクトの技術スタックにかかわらず残します。プロダクト固有の検査は `docs/development-guidelines.md` のプロダクトの確認コマンドに書けば、段1で実行されます（`docs/procedures/add-feature.md` の「プロダクトの道具の導入」）。

---

### `/review-docs <ドキュメントパス>`

**用途**: 特定のドキュメントの品質を詳細レビューする。

**実行例**:
```
/review-docs docs/product-requirements.md
```

**動作フロー**:
1. `doc-reviewer` エージェントを起動
2. 完全性・明確性・一貫性・実装可能性・測定可能性の5観点で評価
3. スコアと改善提案をレポートとして出力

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

`commands/add-feature.md` の段1にある `uv run pytest` / `uv run ruff check` / `uv run basedpyright` は、ハーネス自身（`scripts/`・`tests/`・フック）を検証するハーネスの必須コマンドです。プロダクトが Python 以外でも削除しません。

プロダクトの検査（例: Node.js なら `npm test`、`npm run lint`）は、段1を編集するのではなく、`docs/development-guidelines.md` のプロダクトの確認コマンドに書きます。段1はそれも実行します。プロダクトの道具の設定の対象ファイルは、`docs/procedures/add-feature.md` の「プロダクトの道具の導入」にあります。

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
