# 派生プロジェクトのカスタマイズ手順（残す・外すの基準と差分の記録）

派生プロジェクトが、配布物を残すか外すかを判断し、正典から意図的に変えた箇所を記録するための手順書である。ハーネス中立の正であり、どのハーネスでも同じ手順で行う。

- プロダクトの道具の設定は、それを初めて使う機能の作業で入れる（`docs/procedures/add-feature.md`の「プロダクトの道具の導入」）
- 正典の新しい版を取り込む同期は`docs/procedures/derived-project-rollout.md`に従う

## 判断基準

**残すのが既定である。** 使わないだけなら残す。残しておけば、正典との差が増えず、次の同期で判断し直す必要もない。外すのは、残すと実害があるとき（例: 使わない設定を開発者が使ってしまう、プロダクトの構成と矛盾する）だけにする。

外す前に、次の順に確認する。1つでも当てはまれば外さない。

1. **共通の仕組みを弱めるか**: ローカル品質ゲート、steeringの状態管理、外部有料自動化の禁止を弱める変更は、派生の変更にしない。必要なら正典（platform-harness）へ提案する
2. **方針や手順の正典か**: `AGENTS.md`、`docs/external-automation-policy.md`、`docs/procedures/`は、ほかの文書・検査・アダプタの根拠である。使う頻度が低くても残す
3. **残る機能の検査が減るか**: テストやlintの対象を、削除やskipで減らさないと通せないなら外さない。直してよいのは、外した機能だけを対象とする検査である。1つの検査が残る機能も対象にしているときは、外した機能の部分だけを直す

**検査で落ちないことは、外してよい理由にならない。** 検査は、文書どうしの参照切れを検出しないためである。

外すと決めたら、次を**同じPR**で行う。

1. 下の一覧で、落ちる検査と検出されない参照を確認し、すべて直す
2. `docs/derived-deviations.md`に記録する（「差分の記録」）
3. アダプタを外すときは、add-feature手順のステップ4の基準でG3の要否を判定する
4. ローカル品質ゲートを実行する。一覧は**1つずつ外したとき**の結果なので、複数を外すときは組合せの影響もここで確かめる

## 修正箇所の一覧

「落ちる検査」は、配布物から対象を1つずつ外し、品質ゲートの各検査を実行して確かめた結果である（2026-11-29。`docs/`直下の文書の行は2026-12-10に確かめ直した。2つの `.gitignore` の行は v1.13.0 の配布物で再実測した）。版が変わると結果も変わるため、外すときはもう一度確かめる。「有料自動化lint」は、`scripts/metered_automation_policy.json`の`include_paths`にあるpathがないために、`scripts/metered_automation_lint.py`が異常終了することを指す。このとき`tests/lint/test_metered_automation_lint.py`も落ちる。`exclude_paths`のpathは、なくてもエラーにならない。2026-12-11に、配布しなくなった文書の検査を一覧から外した。

ハーネスゾーンのファイルを外す・変えると、[差分の記録](#差分の記録)に載せるまで、ハーネスゾーンの同一性の検査（下の「ハーネスゾーンの同一性の検査」）が落ちる。ハーネスゾーン全体に適用するため、一覧の「落ちる検査」には書かない。

### 外さないもの

| 対象 | 外すと落ちる検査、または外さない理由 |
|---|---|
| `AGENTS.md`、`docs/procedures/`、`scripts/`、`tests/`のハーネスのテスト、`pyproject.toml`、`uv.lock` | 規範、手順、品質ゲートそのもの。`scripts/`と`tests/`には有料自動化lintの対象も含まれる |
| `docs/external-automation-policy.md` | 外部有料自動化を禁止する方針の正典。外しても落ちる検査はない。外すと、`AGENTS.md`の「品質ゲートと実機受け入れ」、`scripts/metered_automation_policy.json`の`exclude_paths`、`.claude/commands/add-feature.md`、`.claude/skills/development-guidelines/guides/process.md`の4か所に参照が残る（この手順書からの参照を除く）。方針を変えたいときは、正典へ提案する |
| `CLAUDE.md`、`.claude/` | 使わないハーネスでも、共通の手順とテストが参照する。有料自動化lint、`tests/procedures/test_guard_forbidden_words.py`、`tests/hooks/`の収集などが落ちる |
| `.gitignore` | 中身はプロジェクトに合わせて編集できる。外すと `tests/lint/test_tool_output_ignored.py::test_generated_files_are_ignored` が落ちる |
| `.claude/.gitignore` | 外すと `tests/lint/test_tool_output_ignored.py::test_generated_files_are_ignored` と `tests/lint/test_worktree_scan_exclusion.py::test_nested_worktree_checkouts_are_ignored` が落ちる |
| `README.md` | 中身は書き換えてよい。外すと有料自動化lintが落ちる |
| `.github/pull_request_template.md` | 検証の証跡と、人の確認が必要な項目を載せる。`tests/automation/test_workflow_structure.py`が落ちる |
| `.steering/example/` | ステアリングの記入例。新しいステアリングを書くときの見本として残す |

### 理由があれば外せるもの

| 対象 | 既定 | 外すと落ちる検査（同じPRで直す） | 検査で検出されない参照（同じPRで直す） |
|---|---|---|---|
| `.devcontainer/` | 残す | なし | `docs/harness-guide.md`（冒頭の説明、「このテンプレートについて」、前提条件、セットアップ）、`docs/repository-structure.md` |
| `.mcp.json.example` | 残す | なし | `docs/harness-guide.md`。add-feature手順の記述は、設定の種類を示す例なので変えない |
| `.github/workflows/local-quality-gate.yml` | 残す（任意の手動ミラー。状態の扱いは`docs/external-automation-policy.md`） | `tests/automation/test_workflow_structure.py`のワークフローの検査だけを外す。PRテンプレートの検査と、旧名がないことの検査は残す。`.github/`は残すため、有料自動化lintは落ちない | `docs/harness-guide.md`（GitHub Actionsの説明） |
| `.codex/`と`.agents/`（Codex） | 残す | 有料自動化lint（`.codex`）、`tests/procedures/test_guard_forbidden_words.py` | `docs/harness-guide.md`（「このテンプレートについて」、「ハーネスの選択」の表と「3ハーネス」の説明、「開発者（ハーネスエンジニア）向け」）。共通の手順書の記述は変えない |
| `.kiro/`（Kiro） | 残す | 有料自動化lint（`.kiro`）、`tests/adapters/test_stop_hook_absence.py`、`tests/procedures/test_guard_forbidden_words.py` | `docs/harness-guide.md`（「このテンプレートについて」、「ハーネスの選択」の表と「3ハーネス」の説明、「開発者（ハーネスエンジニア）向け」）。共通の手順書の記述は変えない |
| `docs/harness-guide.md` | 残す | 有料自動化lint | `README.md` |
| `docs/product-requirements.md`、`docs/functional-design.md`、`docs/architecture.md`、`docs/repository-structure.md`、`docs/development-guidelines.md` | 残す（setup-projectで書く） | 有料自動化lint | setup-projectの手順と各ハーネスの呼び出し口、文書を作るスキル。外した文書を再び作らないように、記録に理由を書く |
| `docs/glossary.md` | 残す（setup-projectで書く） | なし | 上の行と同じ |

`docs/`直下の文書を足す・外すとき、`AGENTS.md`などハーネスのファイルは直さない。`docs/`直下のMarkdownは、そのままadd-feature手順ステップ4の対象文書(文書レビューの対象)になる。

有料自動化lintが落ちるときは、外したpathだけを`include_paths`から消す。**残っている指示面のpathは消さず、`exclude_paths`も増やさない**（除外を増やす条件は`docs/external-automation-policy.md`に従う）。

共通の手順書を変えないのは、同期で正典の内容に置き換わるためである。外したものが手順書に出てきたら、[差分の記録](#差分の記録)に従って対象外と読み替える。

表にないものを外すときは、ファイル名とディレクトリ名でリポジトリ全体（隠しディレクトリを含む）を検索し、上の判断基準に従う。

## 差分の記録

正典からの意図的な差分は、`docs/derived-deviations.md`に記録する。次の同期で、意図した差分と取り込み漏れを区別するためである。初めて差分を記録するときに、下の「書式」に従って作る。

### 記録するもの・しないもの

| 区分 | 例 | 記録 |
|---|---|---|
| 配布されたpathを外した | `.devcontainer/`を外した | する |
| 配布されたファイルを変えた | 外したアダプタに合わせて`scripts/metered_automation_policy.json`を直した | する |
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

- 派生で変えたファイルは、ゾーンにかかわらず`docs/derived-deviations.md`の記録が優先する（例外は下の統合の規則の前文）。記録がない派生の変更の扱いは、`docs/procedures/derived-project-rollout.md`の「派生固有差分の記録の使い方」に従う
- 配布物ではないpath（対象にだけあるもの）の扱いは、`docs/procedures/derived-project-rollout.md`のフェーズ2に従う

次の統合規則は、ゾーンから導く初期案に優先する。旧版の`AGENTS.md`・`docs/harness-guide.md`の行は、`docs/derived-deviations.md`の記録の行にも優先する（その2つを対象にした記録の行は、内容を移した後で消す）。Git の除外設定の分離にも、下の「Git の除外設定の分離と初期配布の変更」の規則を適用する。ここにない混在ゾーンのファイルのうち、派生が前回の同期元から変えていないもの（前回の同期元の配布物の版と内容が同じで、`docs/derived-deviations.md`に行がないもの）は、統合する派生の変更がないため、配布物の版を取る（Replace）。前回の同期元が`不明`なら、この扱いはしない。それ以外の、ここにない混在ゾーンのファイル・節は、正典の更新と派生の変更をG2で統合する。

内容を移す行では、移し先に同じ事実がすでにあれば、移さずに消す。移す順序と同期での段取りは、`docs/procedures/derived-project-rollout.md`の「v1.11.0への移行（v1.10.0以前の派生）」に従う。

| 対象 | 統合の仕方 |
|---|---|
| `AGENTS.md`の「プロダクト固有層」（正典では削除した節。旧版の`AGENTS.md`を持つ派生にだけある） | Merge manually。節の中身を永続的ドキュメント（概要はPRD。エージェント向けの約束は`docs/development-guidelines.md`）へ移してから節を消す。移し終えるまで正典の版で上書きしない。節の中の永続的ドキュメント一覧の行は移さずに消す（`docs/`直下の実ファイルが対象文書になる。派生が足した文書の説明は、要ればその文書の冒頭へ移す）。節の中の「記憶層の運用」「初回セットアップ」は正典では別の節へ移ったため、派生で変えていなければそのまま消し、変えていれば`docs/derived-deviations.md`の記録と照らしてG2で統合する |
| `AGENTS.md`の「技術スタック固有層」のうち記入欄2つ（プロダクトの技術スタック、プロダクトの確認コマンド。正典では削除した節。旧版の`AGENTS.md`を持つ派生にだけある） | Merge manually。プロダクトの技術スタックは`docs/architecture.md`へ、プロダクトの確認コマンドは`docs/development-guidelines.md`へ移してから節を消す。移し終えるまで正典の版で上書きしない |
| 旧版の`AGENTS.md`で派生が書き足した、上の2行にない内容（エージェント向けの約束等。混在ゾーンだった版で書き足したもの） | Merge manually。エージェント向けの約束は`docs/development-guidelines.md`へ、プロダクトの情報は永続的ドキュメントへ移してから、正典の版で置き換える |
| 旧版の`docs/harness-guide.md`の「前提条件」「含まれるツール」の表に派生が足したプロダクトの道具の行 | Merge manually。`docs/architecture.md`へ移してから、正典の版で置き換える |
| `.python-version` | 統合後の `pyproject.toml` の `requires-python` とプロダクトの実行要件に合う、派生の既存の版指定を保つ。派生に指定がなく、配布の指定が両方の要件に合う場合は Add。配布の指定が合わない場合や既存の指定が競合する場合は、統合後の範囲とプロダクトの実行要件の両方を満たす版指定を選び、同期の計画または競合裁定に記録する |
| `uv.lock` | `pyproject.toml`を統合した後、`uv lock`で作り直す |

### Git の除外設定の分離と初期配布の変更

- ルートの `.gitignore` と `README.md` は、テンプレートから新規作成するときの初期値を配る。同期では派生の内容を Preserve とする。README がない場合も同期で追加しない。旧派生で README がなく、有料自動化 lint がそのパスを必須としている場合は、派生側で欠落の経緯と既存の差分記録を確認し、品質ゲートの扱いを G1 の計画で決める。そこで解決できない競合は G2 で裁定する。検査範囲を調整する場合は、上の「修正箇所の一覧」に従う。README の書き換え時期は、[add-feature 手順の「プロダクトの道具の導入」](add-feature.md#プロダクトの道具の導入)に従う。
- `docs/derived-deviations.md` は、旧配布物との一致や前回の同期元が分かるかどうかにかかわらず Preserve とする。正典での削除と配布終了のどちらの一般規則よりも、この扱いを優先する。旧雛形の前文に初回の同期で追加するという説明が残っていれば、その説明をこの手順への参照に置き換え、派生の記録行は保持する。まだ存在しないときは、上の「差分の記録」に従う。
- 分離前の版から取り込むときだけ、ルートの `.gitignore` を一度整理する。新しい `.claude/.gitignore` を導入し、ルートから同じ効力を持つ旧規則とその説明を外す。対象は Claude のローカル設定（`.claude/settings.local.json`）、フックの揮発状態、入れ子の作業ツリーである。前回の配布物と派生の設定を照合し、前回の配布物を確定できなければ今回の入れ子の設定と照合する。派生独自の規則と否定パターンの効力を比較する。入れ子の設定はルートの設定に優先するため、既存の否定パターンをルートに残すだけでは効力が変わることがある。競合は、上の「判断基準」と品質ゲートの検査に照らして計画で扱いを決め、G1 で解決できなかったものだけを G2 で裁定する。除外のテストを調整できるのは、対象機能を外す裁定で、その機能だけを検査していた場合に限る。再包含を保持すると決めた場合は、効力を持つ位置に例外を置き、ハーネスゾーンの変更は上の「差分の記録」に従う。
- ルートの設定で Python のキャッシュと Playwright MCP の既定出力が除外されることを確かめ、必要な規則を今回の配布物の初期値から補う。ルートの設定に関する旧差分記録のうち、プロジェクトの規則を保持するだけの行は、移行後に消す。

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
- コマンド例は書かない。この文書は有料自動化lintの検査対象ではないためである。手順が必要なら`docs/procedures/`の文書に書き、ここから参照する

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
