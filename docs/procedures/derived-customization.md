# 派生プロジェクトのカスタマイズ手順（残す・外すの基準と差分の記録）

派生プロジェクトが、配布物を残すか外すかを判断し、正典から意図的に変えた箇所を記録するための手順書である。ハーネス中立の正であり、どのハーネスでも同じ手順で行う。

- プロダクトの道具の設定は、それを初めて使う機能の作業で入れる（`docs/procedures/add-feature.md`の「プロダクトの道具の導入」）
- 正典の新しい版を取り込む同期は`docs/procedures/derived-project-rollout.md`に従う

## 判断基準

**残すのが既定である。** 使わないだけなら残す。残しておけば、正典との差が増えず、次の同期で判断し直す必要もない。外すのは、残すと実害があるとき（例: 使わない設定を開発者が使ってしまう、プロダクトの構成と矛盾する）だけにする。

外す前に、次の順に確認する。1つでも当てはまれば外さない。

1. **共通の仕組みを弱めるか**: ローカル品質ゲート、steeringの状態管理、外部有料自動化の禁止を弱める変更は、派生の変更にしない。必要なら正典（platform-harness）へ提案する。配布された道具（`scripts/`）は、弱めない変更も派生で行わずに提案する。やむを得ず変えるときは、正典の同期元のタグから`scripts/tests/`（`test_template_distribution.py`を除く）と`tests/lint/test_tool_contracts.py`を一時的に同じパスへ取り出し、パスを指定して動かす
2. **方針や手順の正典か**: `AGENTS.md`、`docs/external-automation-policy.md`、`docs/procedures/`は、ほかの文書・検査・アダプタの根拠である。使う頻度が低くても残す
3. **残る機能の検査が減るか**: テストやlintの対象を、削除やskipで減らさないと通せないなら外さない。直してよいのは、外した機能だけを対象とする検査である。1つの検査が残る機能も対象にしているときは、外した機能の部分だけを直す

**検査で落ちないことは、外してよい理由にならない。** 検査は、文書どうしの参照切れを検出しないためである。

外すと決めたら、次を**同じPR**で行う。

1. 下の一覧で、落ちる検査と検出されない参照を確認し、すべて直す
2. `docs/derived-deviations.md`に記録する（「差分の記録」）
3. ローカル品質ゲートを実行する。一覧は**1つずつ外したとき**の結果なので、複数を外すときは組合せの影響もここで確かめる

## 修正箇所の一覧

「落ちる検査」は、配布物から対象を1つずつ外し、品質ゲートの各検査を実行して確かめた結果である（すべての行を2026-12-24に、有料自動化の検査とフックを外した後の配布物で確かめ直した）。版が変わると結果も変わるため、外すときはもう一度確かめる。

ハーネスゾーンのファイルを外す・変えると、[差分の記録](#差分の記録)に載せるまで、ハーネスゾーンの同一性の検査（下の「ハーネスゾーンの同一性の検査」）が落ちる。ハーネスゾーン全体に適用するため、一覧の「落ちる検査」には書かない。

### 外さないもの

| 対象 | 外すと落ちる検査、または外さない理由 |
|---|---|
| `AGENTS.md`、`docs/procedures/`、`scripts/`、`tests/`のハーネスのテスト、`pyproject.toml`、`uv.lock` | 規範、手順、品質ゲートそのもの |
| `docs/external-automation-policy.md` | 外部有料自動化を禁止する方針の正典。外しても落ちる検査はない。外すと、`AGENTS.md`の「品質ゲートと実機受け入れ」、`.claude/skills/development-guidelines/guides/process.md`の2か所に参照が残る（この手順書からの参照を除く）。方針を変えたいときは、正典へ提案する |
| `CLAUDE.md`、`.claude/` | 使わないハーネスでも、共通の手順とテストが参照する。`tests/procedures/test_guard_forbidden_words.py`、`tests/lint/test_type_check_scope.py`などが落ちる |
| `.gitignore` | 中身はプロジェクトに合わせて編集できる。外すと `tests/lint/test_tool_output_ignored.py::test_generated_files_are_ignored` が落ちる |
| `.claude/.gitignore` | 外すと `tests/lint/test_tool_output_ignored.py::test_generated_files_are_ignored` と `tests/lint/test_worktree_scan_exclusion.py::test_nested_worktree_checkouts_are_ignored` が落ちる |
| `README.md` | プロジェクトの入口。中身は書き換えてよい。外しても落ちる検査はない |
| `.github/pull_request_template.md` | 検証の証跡と、人の確認が必要な項目を載せる。外しても落ちる検査はない |
| `.steering/example/` | ステアリングの記入例。新しいステアリングを書くときの見本として残す |

### 理由があれば外せるもの

| 対象 | 既定 | 外すと落ちる検査（同じPRで直す） | 検査で検出されない参照（同じPRで直す） |
|---|---|---|---|
| `.devcontainer/` | 残す | なし | `docs/harness-guide.md`（冒頭の説明、「このテンプレートについて」、前提条件、セットアップ）、`docs/repository-structure.md` |
| `.mcp.json.example` | 残す | なし | `docs/harness-guide.md`。add-feature手順の記述は、設定の種類を示す例なので変えない |
| `.github/workflows/local-quality-gate.yml` | 残す（任意の手動ミラー。状態の扱いは`docs/external-automation-policy.md`） | `tests/automation/test_workflow_structure.py`のワークフローの検査だけを外す。旧名がないことの検査は残す | `docs/harness-guide.md`（GitHub Actionsの説明） |
| `.codex/`と`.agents/`（Codex） | 残す | `tests/procedures/test_guard_forbidden_words.py` | `docs/harness-guide.md`（「このテンプレートについて」、「ハーネスの選択」の表と「3ハーネス」の説明、「開発者（ハーネスエンジニア）向け」）。共通の手順書の記述は変えない |
| `.kiro/`（Kiro） | 残す | `tests/adapters/test_stop_hook_absence.py`、`tests/procedures/test_guard_forbidden_words.py` | `docs/harness-guide.md`（「このテンプレートについて」、「ハーネスの選択」の表と「3ハーネス」の説明、「開発者（ハーネスエンジニア）向け」）。共通の手順書の記述は変えない |
| `docs/harness-guide.md` | 残す | なし | `README.md` |
| `docs/product-requirements.md`、`docs/functional-design.md`、`docs/architecture.md`、`docs/repository-structure.md`、`docs/development-guidelines.md` | 残す（setup-projectで書く） | なし | setup-projectの手順と各ハーネスの呼び出し口、文書を作るスキル。外した文書を再び作らないように、記録に理由を書く |
| `docs/glossary.md` | 残す（setup-projectで書く） | なし | 上の行と同じ |

`docs/`直下の文書を足す・外すとき、`AGENTS.md`などハーネスのファイルは直さない。`docs/`直下のMarkdownは、そのままadd-feature手順ステップ4の対象文書(文書レビューの対象)になる。

共通の手順書を変えないのは、同期で正典の内容に置き換わるためである。外したものが手順書に出てきたら、[差分の記録](#差分の記録)に従って対象外と読み替える。

表にないものを外すときは、ファイル名とディレクトリ名でリポジトリ全体（隠しディレクトリを含む）を検索し、上の判断基準に従う。

## 差分の記録

正典からの意図的な差分は、`docs/derived-deviations.md`に記録する。次の同期で、意図した差分と取り込み漏れを区別するためである。初めて差分を記録するときに、下の「書式」に従って作る。

### 記録するもの・しないもの

| 区分 | 例 | 記録 |
|---|---|---|
| 配布されたpathを外した | `.devcontainer/`を外した | する |
| 配布されたファイルを変えた | 外したアダプタに合わせて`docs/harness-guide.md`を直した | する |
| 想定済みの差分（下の節）のうち`Preserve`のもの（プロジェクトゾーンのファイルと、混在ゾーンの統合の規則で`Preserve`とされたファイル・節） | setup-projectで`docs/architecture.md`を書いた | しない |
| add-feature手順の「プロダクトの道具の導入」で、どの派生も行う`pyproject.toml`の変更と、それに伴う`uv.lock`の更新 | `pyproject.toml`の`name`・`description`と、basedpyrightの`include`へのアプリのディレクトリの追加 | しない |
| 想定済みの差分（下の節）のうち`Merge manually`のもの（混在ゾーンのファイル）の変更で、上の行に当たらないもの | `pyproject.toml`にlintの除外を足した | 変えた内容を記録する |
| 正典にないpathを足した | `src/`、`tests/app/`、プロダクトの設定ファイル | しない（正典と比べる対象がない） |

### 想定済みの差分

派生が書き換える前提で配布しているもの（プロジェクトゾーンと混在ゾーンのファイル）と、同期時の分類の初期案である。正典の更新が届くように、派生ごとの記録ではなく、この手順書に置く。

**配布物の各ファイルがどのゾーンに属するかの正は、同期元releaseの`distribution/template-manifest.json`の`zones`である。** この手順書にはゾーンの所属（pathの一覧）を書かない。ゾーンから、同期時の分類の初期案を次のとおり導く。

| ゾーン | 意味 | 同期時の分類の初期案 |
|---|---|---|
| ハーネス（`harness`） | ハーネスの持ち物。派生では変えない前提 | Replace（対象にないときはAdd） |
| プロジェクト（`project`） | プロジェクトの持ち物。派生が書く前提 | Preserve（対象にないときはAdd。派生が外したものは記録に従い、ない状態を保つ） |
| 混在（`mixed`） | 1つのファイルに、ハーネスとプロジェクトの内容がある。正典の改善で分けていく | Merge manually。下の統合の規則に個別の定めがあるファイル・節は、その定めが優先する |

- 派生で変えたファイルは、ゾーンにかかわらず`docs/derived-deviations.md`の記録が優先する。記録がない派生の変更の扱いは、`docs/procedures/derived-project-rollout.md`の「派生固有差分の記録の使い方」に従う
- 配布物ではないpath（対象にだけあるもの）の扱いは、`docs/procedures/derived-project-rollout.md`のフェーズ2に従う

次の表と、下の「派生の内容を守るファイル」の規則は、ゾーンから導く初期案に優先する。どちらにもない混在ゾーンのファイルのうち、派生が前回の同期元から変えていないもの（前回の同期元の配布物の版と内容が同じで、`docs/derived-deviations.md`に行がないもの）は、統合する派生の変更がないため、配布物の版を取る（Replace）。前回の同期元が`不明`なら、この扱いはしない。それ以外の、どちらにもない混在ゾーンのファイル・節は、正典の更新と派生の変更をG2で統合する。

| 対象 | 統合の仕方 |
|---|---|
| `.python-version` | 統合後の `pyproject.toml` の `requires-python` とプロダクトの実行要件に合う、派生の既存の版指定を保つ。派生に指定がなく、配布の指定が両方の要件に合う場合は Add。配布の指定が合わない場合や既存の指定が競合する場合は、統合後の範囲とプロダクトの実行要件の両方を満たす版指定を選び、同期の計画または競合裁定に記録する |
| `uv.lock` | `pyproject.toml`を統合した後、`uv lock`で作り直す |

### 派生の内容を守るファイル

- ルートの `.gitignore` と `README.md` は、テンプレートから新規作成するときの初期値を配る。同期では派生の内容を Preserve とする。README がない場合も同期で追加しない。README の書き換え時期は、[`product-tooling.md`](product-tooling.md)に従う。
- `docs/derived-deviations.md` は、旧配布物との一致や前回の同期元が分かるかどうかにかかわらず Preserve とする。正典での削除と配布終了のどちらの一般規則よりも、この扱いを優先する。まだ存在しないときは、上の「差分の記録」に従う。
- ルートの設定で Python のキャッシュと Playwright MCP の既定出力が除外されることを `git check-ignore` で確かめ、必要な規則を今回の配布物の初期値から補う。

### 書式

`docs/derived-deviations.md`に「正典からの意図的な差分」の文書見出しと、`## 差分の一覧`の節を置く。その節に次の形式の表を置き、1つの差分を1行で書く。

| 列 | 書くこと |
|---|---|
| 対象 | リポジトリルートからのpath。文書の一部だけなら、pathと節の見出し |
| 種類 | `削除`（外した）または`変更`（中身を変えた） |
| 内容 | 正典と何が違うか |
| 理由 | なぜ変えたか。元に戻す条件があれば、それも書く |
| 同期時の分類 | `Preserve`または`Merge manually`（展開手順の既存の分類。新しい分類は作らない） |
| 記録 | 差分を決めたIssueまたはPR |

- **外したpathは、種類を`削除`、分類を`Preserve`とする。** 「ない状態を保つ」という意味である。`Exclude`は、キャッシュなど同期の対象にならないものに使うため、ここでは使わない
- 外したことに伴って直したテスト・設定・文書は、別の行に`変更`として書く。正典の更新も取り込めるように、分類は`Merge manually`を基本とする
- 理由の列が、配布から外れた手順など今はない根拠を指すようになったら、今の根拠（手順書の節）に直す。入れた経緯は記録の列のIssue・PRで追えるため、理由の列に残すなら括弧書きで短くする（例: 「add-feature手順の「プロダクトの道具の導入」に当たる変更（入れた経緯は#2）」）
- コマンド例は書かない。手順が必要なら`docs/procedures/`の文書に書き、ここから参照する

下の表の見出し行と区切り行を使い、実際の差分だけを書く。

| 対象 | 種類 | 内容 | 理由 | 同期時の分類 | 記録 |
|---|---|---|---|---|---|
| `.devcontainer/` | 削除 | ディレクトリごと外した | ローカル環境だけで開発する | Preserve | #12 |
| `docs/harness-guide.md`の「前提条件」 | 変更 | devcontainerの前提を、ローカル環境の前提に変えた | `.devcontainer/`を外したため | Merge manually | #12 |

### 記入のタイミング

- **差分を作る・変える・なくすPR**: 変更と同じPRで記録を直す。正典に戻した差分は行を消す（履歴はGitとPRに残る）
- **同期のPR**: G2で決めた内容を反映する。同期での使い方は`docs/procedures/derived-project-rollout.md`に従う

## ハーネスゾーンの同一性の検査

ローカル品質ゲートの検査の1つ（`scripts/harness_checksum_lint.py`）は、派生のハーネスゾーンのファイルが、取り込んだreleaseの配布物と同一であることを、チェックサムの記録と比べて確かめる。上の差分の記録にあるファイルは比較から除く。

**この節は、配布物を作る側とこの検査の約束の正である。** 配布物の生成も同期も、記録の形をこの節に合わせる。

### チェックサムの記録

配布物の`.platform-harness-source.json`に、キー`harness_checksums`で次の形に書く。

```json
"harness_checksums": {
  "algorithm": "sha256",
  "files": {
    "AGENTS.md": "64桁の小文字の16進数"
  }
}
```

- `files`には、配布物を作る側がハーネスゾーンと宣言したファイル（正典の`distribution/template-manifest.json`の`zones`の`harness`）を、すべて書く（空の`files`は記録として扱わない）。混在・プロジェクトのゾーンのファイルは書かない
- キーはリポジトリルートからのPOSIXの相対path（`..`と絶対pathは不可）、値はSHA-256である。`algorithm`は`sha256`だけとする
- ハッシュは、**配布時の変換の後の内容**（配布物にあるバイト列）から取る。正典のタグの内容とは、変換のあるファイルで違う
- 実行bitは記録しない
- 派生はこの記録を書き換えない。同期で、同期元releaseの配布物の版に置き換える（`docs/procedures/derived-project-rollout.md`）

### 差分の記録の読み方

- `docs/derived-deviations.md`の「差分の一覧」の節の表だけを読む。ファイルがなければ除外は0件として検査する
- 各行の「対象」の列の、最初のバッククォートで囲んだ内容を読む。それが正規化された相対path（`..`と絶対pathを含まない）なら対象にし、そうでなければその行は何も除かない。`/`で終われば、その下のファイルをすべて除く
- 節だけを書いた行（pathと節の見出し）でも、ファイル全体が比較から外れる。節の差分を記録すると、そのファイルのほかの部分の変更も検査されなくなる
- 種類（`削除`・`変更`）は区別しない
- 除いたファイルは、検査のたびに一覧で表示される。正典に戻した差分は、記録の行を消して比較に戻す

### 結果と直し方

| 状態 | 結果 |
|---|---|
| 正典（`.platform-harness-source.json`がなく、正典だけに置く目印`.platform-harness-canonical`がある） | 比べる相手がないため、スキップする |
| `.platform-harness-source.json`がない、または`harness_checksums`がない（チェックサムを記録する前の版から作り、まだ記録を取り込んでいない派生） | 落ちる。同期元releaseの配布物から`.platform-harness-source.json`を取り込む |
| 記録と違うファイル・ないファイルがある | 落ちて、ファイルごとに「変更」「欠落」を表示する |

違うファイルは、ファイルごとに次のどちらかで直す。

- **意図しない変更**（同期での取り込み漏れ、手での編集）: 正典の版に戻す。同期元releaseの配布物（配布テンプレートの対応するcommit）から、そのファイルを取り直す
- **意図した差分**: 上の判断基準に従い、`docs/derived-deviations.md`に記録する

内容が同じに見えて落ちるときは、改行の変換（Gitの`core.autocrlf`等）を確かめる。
