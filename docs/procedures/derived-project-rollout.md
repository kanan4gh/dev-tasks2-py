# 派生プロジェクトのオンデマンド展開手順

リリース済みplatform-harness正典を、ユーザーが指定した1つの派生プロジェクトへ安全に展開する手順である。候補と状態は [platform-harnessの派生プロジェクト台帳](https://github.com/kanan4gh/platform-harness/blob/main/docs/derived-projects.md) で管理する。

## 原則

- 展開単位は`1 platform-harness release × 1 GitHub remote × 1 feature branch × 1 PR`とする。
- 台帳登録だけで展開を開始しない。G0でユーザーが対象remoteを指定する。
- 対象リポジトリ内に独立Issue・steering・feature branchを作り、実行・承認・履歴を対象remoteへ閉じ込める。
- dirtyな既存checkoutを清掃・stash・上書きして移行を始めない。最新baseからclean worktreeまたはclean cloneを用意する。
- プロダクトの情報と技術スタック（永続的ドキュメント）、ハーネス固有差分を正典コピーで暗黙に上書きしない。
- GitHub Actions自動run、GitHub APIに依存する自動同期、有料LLM headless modeを必須経路にしない。

## 実行主体と権限

### 通常実行者

移行前の通常作業は、対象リポジトリの既存ハーネスと、それが対応するAIエージェントが実行する。たとえば旧Claude専用ハーネスの通常実行者はClaude Codeである。

### Bootstrap executor

旧ハーネスに現在のAIエージェント用アダプタがない場合、ユーザーがG0とG1で承認した本展開手順を一時的な権限根拠として、外部AIエージェントが`bootstrap executor`として移行できる。

- bootstrap executorは旧ハーネスを実行したことにしない。
- 旧`CLAUDE.md`等からプロダクト固有規則、技術スタック、テスト、Git運用を抽出して制約として守る。
- Claude固有のツール名・コマンド呼び出しを別エージェントが模倣しない。
- 対象リポジトリのIssue・steering・feature branchへ全変更と判断を記録する。
- Claude Codeをbootstrap executorに選ぶこともできるが必須ではない。

### Authority handoff

新しい`AGENTS.md`と対象エージェント用アダプタが導入され、人にレビューされた時点を`authority handoff`とする。handoff後の通常作業は対象リポジトリの新しい`AGENTS.md`と各アダプタに従う。

移行完了の証拠として、bootstrap executor、handoff対象commit、handoff後に使用したハーネスをtasklistへ記録する。

## 人による承認ゲート

| ゲート | 人の判断 | エージェントが準備するもの |
|---|---|---|
| G0 対象選択・阻害要因裁定 | 対象remoteを指定し、競合PR等をマージ・破棄・新移行へ引継ぎのいずれにするか裁定 | 候補・状態・競合範囲・再preflight結果 |
| G1 計画承認 | 対象側requirements / design / tasklistを承認 | 差分調査、manifest、検証計画、bootstrap executor |
| G2 競合裁定 | 既存固有設定を保持・置換・統合のどれにするか | ファイル単位の比較と選択肢 |
| G3 対話型受入 | Claude / Codex / KiroのUI・権限・終了非ブロック・状態/lint経路を人が操作 | 無課金の実機手順と記録テンプレート |
| G4 マージ | PRをレビューしてマージ | ローカル品質ゲート、差分、受入証跡 |

G2はG1で裁定できなかった実競合がある場合だけ停止する。競合がなければ、G1で承認されたtasklist完了まで自動継続する。

## フェーズ0: G0対象選択とpreflight

### 対象の再確認

1. [platform-harnessの派生プロジェクト台帳](https://github.com/kanan4gh/platform-harness/blob/main/docs/derived-projects.md)からユーザーが指定したremoteを特定する。
   - 台帳にそのremoteの行がなければ、その旨をpreflightに記録して進め、フェーズ5の台帳の更新で行を足す。
2. GitHub上のdefault branch、archive / template状態、最新commitを確認する。
3. 利用するremote-tracking refをfetchした日時・方法とcommit OIDを記録する。
4. ローカルcheckoutのdirty / ahead / behind、active Issue / PR / branchを確認する。
5. 同一remoteの複数checkoutがある場合、勝手に統合せず、参照用・作業用・除外を区別する。
6. 同期元platform-harness release tagとcommitを確認する。未リリースmainを同期元にしない。
   - 同期元releaseの手順書（本書と`derived-customization.md`）と、配布物の範囲とゾーンを宣言したmanifestは、platform-harnessの同期元のrelease tagから読む（例: 正典のcloneで`git show <tag>:<path>`、またはGitHubのAPI）。派生の手元にあるのは前回の同期元の版の手順書で、manifestは配布物に含まれないためである。以降の「同期元release版の手順書」と「同期元releaseの`distribution/template-manifest.json`」は、ここで読んだものを指す。「同期元releaseの配布物」は、tagの内容ではなく、下の箇条で引く配布物のcommitを指す（フェーズ2）。
   - あわせて**前回の同期元**（対象が今の内容を取り込んだrelease）も確認する。対象の過去の展開完了記録、台帳の`Last source`、`.platform-harness-source.json`の`source_tag`の順に調べる。`.platform-harness-source.json`は、配布テンプレートから作成した派生と、この記録を同期で置き換えるようになった版（チェックサムの記録`harness_checksums`を持つ版）以降を取り込んだ派生では、最後に取り込んだreleaseを表す。それより前の版で同期した派生では、作成時のreleaseのままのことがある。確定できなければ`不明`と記録する。
   - 前回と今回の同期元releaseに対応する配布物のcommitは、platform-harnessの公開記録（置き場は[platform-harnessの配布手順](https://github.com/kanan4gh/platform-harness/blob/main/docs/procedures/template-distribution.md)の「公開記録」）の`template commit / PR`の行から、同節の規則に従って選ぶ。公開記録そのものが見つからない場合は、配布テンプレートの履歴で、`.platform-harness-source.json`の`source_tag`がそのreleaseになったcommitを探す。
7. clean worktreeまたはclean cloneの方式と予定pathを記録する。branch付き作業場所は、阻害要因の解消とbase OIDの再確認後、対象側Issueを作成してから確保する。

activeな移行PRや同じ正典ファイルを変更するbranchがある場合、対象を`on-hold`としてG1へ進まない。G0で既存PRをマージする、破棄する、新移行へ引き継ぐ、のいずれかを人が裁定し、阻害要因の解消とbase OIDを再preflightで確認してから対象側Issueを開始する。引継ぎを選んだ後のファイル単位の統合方法だけをG2で裁定する。

### Preflight記録

同期用の`requirements.md`を作るときに、「G3受け入れの要否判定」の後へ次の「展開preflight」節を足して記録する。

```markdown
## 展開preflight
- 対象remote: OWNER/REPOSITORY
- default branch / OID: main / SHA
- remote確認日時・方法: YYYY-MM-DD / fetch済みremote-tracking ref等
- archive / template状態: ...
- local checkout: path（参考。一意キーではない）
- dirty / ahead / behind: ...
- active Issue / PR / branch: ...
- 同期元: platform-harness vX.Y.Z / SHA
- 前回の同期元: platform-harness vX.Y.Z / SHA（確定できなければ「不明」）
- bootstrap executor: Claude Code / Codex / Kiro / other
- 取り込みの経路: 手で同期 / copier（版）と、copierなら「使ってよい条件」（フェーズ3）を満たす根拠
- 作業隔離: worktreeまたはclean cloneの方式と予定path（作成後に確定pathを記録）
```

## フェーズ1: 対象側SDDとG1計画承認

1. 対象リポジトリで同期用GitHub Issueを作成する。
2. `feature/sync-platform-harness-vX-Y-Z`形式のfeature branchをclean隔離環境に作る。
3. 対象側の規則に従い、同期用steeringのrequirements / design / tasklistを作る。
4. 対象側の`docs/derived-deviations.md`と、**同期元release版**の`docs/procedures/derived-customization.md`（判断基準と「想定済みの差分」）を読む。対象側に記録がなければ、台帳の`Local caution`、過去の展開完了記録、次の項目5で分かる派生側の変更から意図的な差分の候補を作り、G1で確認する。
5. 次の2つの差分を分けて調べ、派生固有差分の記録と合わせて同期manifestを作る。
   - **前回の同期元と対象の差分**: 派生側の変更
   - **前回の同期元と今回の同期元の差分**: 正典側の更新。派生側の変更として扱わない
   - 前回の同期元が`不明`なら、今回の同期元と対象の差分だけでは2つを区別できない。記録にも「想定済みの差分」にもない差分は`Merge manually`とし、G2で確認する。
   - `.python-version` の追加・変更がある場合や、統合で Python の互換範囲・実行要件が変わる場合は、[派生での統合の規則](derived-customization.md#想定済みの差分)に従って扱いを計画する。
   - 削除・改名・配布から外れたpathを派生が変えていないかは、フェーズ3の「取り込みの前後の確認」の事前の確認で調べる。手で同期する経路では、この調査の中で行う（copierの経路で行う時期は同じ節に従う）。
6. bootstrap executorとauthority handoff時点を計画へ明記する。
7. G1で人が計画を承認した後、実装を開始する。

## フェーズ2: 同期manifestとG2競合裁定

どちらの取り込みの経路（フェーズ3。経路はpreflightで記録する）でも、次の同期manifestを作り、G2で競合を裁定する。作る時期は経路で違う。

- 手で同期する経路: manifestはフェーズ1の項目5の調査から作る取り込みの計画で、G1で承認する。
- copierの経路: G1では、経路と版、取り込みの前に行う作業（版ごとの移行のうち取り込みの前の手順）を承認する。manifestは、取り込みの結果と事前の確認から取り込みの後に作る記録である。衝突したpathと、事前の確認で`Merge manually`としたpathは、G1で裁定していない実競合として、G2で裁定する。

```markdown
## 同期manifest

### Preserve（派生固有のまま保持）
- path — 保持理由

### Replace from canonical（正典で置換）
- path — platform-harness release内のsource path

### Add from canonical（正典から新規導入）
- path — platform-harness release内のsource path

### Merge manually（人の裁定が必要）
- path — 競合点と選択肢 / G1で承認する統合内容（いずれか）

### Exclude（同期・コミット対象外）
- path — cache / runtime state / duplicate copy等
```

- `Preserve`は対象リポジトリを正とする。
- `Replace`と`Add`は、**同期元releaseの配布物**（配布テンプレートの、そのreleaseに対応するcommit。または`platform-harness`の配布の手順でそのrelease tagから生成したもの）の内容を正とし、コピー元（配布物のcommit、またはrelease tagと生成の記録）を記録する。正典のrelease tagから直接コピーしない。配布時の変換があるファイルでは内容が違い、ハーネスゾーンの同一性の検査（`derived-customization.md`の「ハーネスゾーンの同一性の検査」）が同期の直後に落ちるためである。
- `Merge manually`はG2で選択肢を提示する。ユーザー裁定前に片方を上書きしない。手で同期する経路で、G1で統合の内容を承認したものは、フェーズ3の「Direct sync」に従う。
- `Exclude`は読み取り・コピー・コミットが不要な実行時資産を含む。秘密情報の内容を記録しない。
- manifest変更が承認済み計画を実質的に変える場合は、design / tasklistへ理由を記録して再承認する。
- manifestでは各具体pathまたは明示した文書sectionをちょうど1分類へ割り当てる。親directoryを分類する場合は例外subpathを同じ行で除外し、別分類との包含・重複を残さない。
- **分類の初期案は、配布物の各pathの持ち主（ゾーン）から導く。** 配布物の各pathのゾーン（ハーネス・プロジェクト・混在）は、同期元releaseの`distribution/template-manifest.json`の`zones`で確認する。所属の一覧の正はmanifestであり、`zones`にないpathにゾーンを推測で割り当てない。同期元releaseのmanifestに`zones`がない（`schema_version`が2より前の）場合は、従来どおりファイルごとに分類を決め、G1で確認する。ゾーンと分類の対応、混在ゾーンのファイルの統合の仕方は、`derived-customization.md`の「想定済みの差分」に従う。派生ごとの記録との優先関係は、下の「派生固有差分の記録の使い方」に従う。
- 正典での削除・改名や配布終了を分類する前に、[統合の規則](derived-customization.md#git-の除外設定の分離と初期配布の変更)でプロジェクトに引き継ぐ例外を確かめる。
- **正典で削除されたpath**は、派生で変えていなければ`Replace`とし、行に「正典で削除（対象からも削除）」と書く。**正典で改名されたpath**は、派生で変えていなければ、旧pathを`Replace`（「新pathへ改名（旧pathを削除）」と書く）、新pathを`Add`とする。どちらも派生で変えていれば`Merge manually`とする。
- **配布から外れたpath**（前回の同期元の配布物にあって、今回の同期元の配布物にないpath。正典には残っていてもよい）は、派生で変えていなければ`Replace`とし、行に「配布から外れた（対象からも削除）」と書く。派生で変えていれば`Merge manually`とする。前回の同期元が`不明`なら、今回の同期元の`distribution/template-manifest.json`の`include_paths`にない、正典由来のpathを候補にしてG1で確認する。
  - 削除すると決めたpathを対象にした`docs/derived-deviations.md`の行は、同じ同期で消す。
- **`.platform-harness-source.json`**（配布物の出所とチェックサムの記録。`distribution/template-manifest.json`の`zones`には宣言されない）は、毎回`Replace`とし、同期元releaseの配布物の版で置き換える。派生で書き換えない。記録の形は`derived-customization.md`の「ハーネスゾーンの同一性の検査」に従う。
- 同期の後、ハーネスゾーンの同一性の検査が落ちたファイルは、次のどちらかで直す。
  - コピー漏れなら、同期元releaseの配布物の版に戻す。
  - G2で派生の変更を残すと決めたものなら、`docs/derived-deviations.md`に記録する。
- 対象にだけあり、正典から配布されたことのないpath（`src/`、`tests/app/`等）は`Preserve`とする。プロジェクトの持ち物だが、配布物ではないため、manifestの`zones`には宣言されていない。記録は要らず、G2の対象にもならない。
- 配布物に含まれない正典専用のファイル（`distribution/`、`tests/distribution/`、正典の目印`.platform-harness-canonical`、`tests/procedures/test_derived_customization.py`等）は、派生へ取り込まず`Exclude`とする。配布の範囲は、同期元releaseの`distribution/template-manifest.json`の`include_paths`で確認する。

### 派生固有差分の記録の使い方

- `docs/derived-deviations.md`の各行と、ゾーンから導いた分類（`derived-customization.md`の「想定済みの差分」）を、manifestの分類の**初期案**にする。同じ対象が両方にあれば、派生の判断である`docs/derived-deviations.md`の行を優先する（例外は`derived-customization.md`の統合の規則の前文）。正典の変更と競合する場合はG2で裁定し、結果を同じ同期PRで記録へ反映する。
- 種類が`削除`の行は`Preserve`（ない状態を保つ）とする。親directoryを`Replace`または`Add`に分類するときは、外したpathを同じ行で例外にし、同期で復活させない。
- 派生側で配布物を変更・削除した差分が、記録にも「想定済みの差分」にもなければ、意図した差分か取り込み漏れかを推測で決めず、`Merge manually`としてG2で裁定する。正典側の更新だけによる差分には当てはめない。
- 差分記録のファイルを新しく作る条件と書式は、[派生での差分の記録](derived-customization.md#差分の記録)に従う。

## フェーズ3: 取り込み（直接同期または移行）

差分の取り込みは、手で同期する経路（下の「Direct sync」。正）で行う。下の「copierの経路」の条件をすべて満たす場合だけ、copierの経路で行ってよい。どちらの経路でも、承認ゲート（G0〜G4）、同期manifestを作ってG2で裁定すること（作る時期はフェーズ2の冒頭）、`docs/derived-deviations.md`への記録、フェーズ4以降は変わらない。版ごとの移行は、該当する変更を取り込む同期の中で行う。経路が指定された移行では、その経路を選ぶ。

### 取り込みの前後の確認（両方の経路）

**事前の確認**: 前回の同期元と今回の同期元の配布物の間で、削除・改名・配布から外れたpathを一覧にし、それを派生が前回の同期元から変えていないかを確かめる。候補を分類する前に、[Git の除外設定の分離と初期配布の変更](derived-customization.md#git-の除外設定の分離と初期配布の変更)で、`docs/derived-deviations.md` を Preserve とする優先規則を確認する。残りはフェーズ2の規則に従って分類する。行う時期は経路で違う。

- 手で同期する経路: フェーズ1の項目5の調査の中で行い、結果をmanifestに入れてG1で確認する
- copierの経路: G1の後、取り込みの前に行う。copierは、削除・配布から外れたpathを、派生で変えていても警告なしに消すためである。結果を取り込みの結果と合わせてmanifestに書き、G2で裁定する

コマンドの例（派生の、preflightで記録したbaseのOIDのclean checkoutで実行する。同期の変更を入れる前なら作業用のworktreeでなくてもよい。手で同期する経路では、上の時期より前に実行した結果を使ってよいが、使う時点でbaseのOIDが変わっていれば実行し直す。`<前回>`と`<今回>`は、同期元releaseに対応する配布テンプレートのcommitまたはtag。引き方はフェーズ0の項目6）:

```bash
git -C <配布テンプレートのclone> diff --name-only --no-renames --diff-filter=D <前回> <今回> |
while read -r file; do
  echo "削除・改名・配布外: $file"
  [ -e "$file" ] || continue
  git -C <配布テンプレートのclone> show "<前回>:$file" | cmp -s - "$file" || echo "  派生で変更あり: $file"
done
```

`--no-renames`により、改名は旧pathの削除として出る。出力を上の規則で分類し、同期manifestに反映する。前回の同期元が`不明`ならこのコマンドは使えないため、フェーズ2の「配布から外れたpath」の規則で候補を作る。

**事後の確認**: 取り込みの後、フェーズ4の前に行う。

1. 衝突の印が残っていない（`git grep -n --untracked -e '^<<<<<<< ' -e '^>>>>>>> '`が何も出さない）。
2. ハーネスゾーンの同一性の検査（`python3 scripts/harness_checksum_lint.py`）が通る。落ちたファイルは、フェーズ2の規則で直す。
3. 同期manifestと裁定の結果を見て、対象から実際に消す旧path（削除・改名・配布終了）への参照が、残すファイルにないことを確かめる。配布終了でも `Preserve` として残したpathへの参照は有効なので、この検索の対象から外す。`.steering/`（履歴）を除いて探し（`git grep -n --untracked -F -e '<旧path>' -- . ':!.steering'`）、新しい参照先へ直すか消す。プロジェクトゾーンの文書は配布物で置き換わらないため、参照が残りやすい。
4. `.python-version` と `uv.lock` は、[派生での統合の規則](derived-customization.md#想定済みの差分)の各行と照合する。`.python-version` を追加・変更したときは、`uv python find --system --no-python-downloads --show-version` で uv が選ぶ版を確認する。版指定の効果を確かめるには、同じ `requires-python` を持つ仮想環境のない一時ディレクトリを2つ用意し、片方だけに同期後の `.python-version` を置いて同じコマンドで比べる。明示指定（`UV_PYTHON` 等）を外し、`UV_PYTHON_PREFERENCE=only-system` を指定し、pyenv の shim の代わりに各 Python の実体があるディレクトリを `PATH` に置く。版指定がなくても同じ版が選ばれたら、互換な別の版が既定で選ばれる探索順で比べる。その条件を用意できない場合は、選ばれた版と、版指定の効果までは判別できなかったことを記録する。
5. copierの経路では、衝突にならずに自動でマージされたファイルを、取り込みの前のcommitとの差分（`git diff <取り込み前のcommit> -- <path>`）で見る。対象は混在ゾーンのファイルである。ハーネスゾーンの自動マージは、2の検査が見る。あわせて、`docs/derived-deviations.md`の種類が`削除`の行のpathが、取り込みの後もないことを確かめる（記録で除いたpathは2の検査が見ないため）。

### Direct sync（手で同期する経路。正）

`current-neutral`な対象では、同期元releaseと対象の共通正典ファイルを比較し、manifestに記載した差分だけを取り込む。既存の永続的ドキュメント（プロダクトの情報と技術スタック）を丸ごとplatform-harness版へ置換しない。

`Merge manually`のファイルは、3者（前回の同期元の配布物の版・今回の同期元の配布物の版・派生の版）で統合する（例: `git merge-file <派生のファイル> <前回の版> <今回の版>`。結果は派生のファイルに書かれる）。前回の同期元が`不明`のときや、前回の同期元の配布物になかったファイルは、基準の版がないため、今回の同期元の配布物の版と派生の版を比べ、違いごとにG1で決める（G1で決めていない違いはG2）。隣り合う行の変更もテキストの衝突になる。G1の前に統合の内容を決められるものは、[同期manifestの雛形](#フェーズ2-同期manifestとg2競合裁定)に従って `Merge manually` に記入し、G1で承認する。G1で承認したmanifestの統合の内容で解ける衝突は、そのとおりに解き、G2にしない。G1で決めていない選択が要る衝突だけを、G2で裁定する（ゲートの表の下の「G2はG1で裁定できなかった実競合がある場合だけ停止する」）。

### copierの経路

**使ってよい条件**（この経路の条件はここだけに書く。1つでも欠ければ、手で同期する経路で行う）:

1. 配布テンプレートに、前回と今回の同期元releaseのタグがあり、両方の版にcopierの設定（`copier.yml`と回答ファイルのテンプレート）がある
2. 前回の同期元が確定している。`不明`だった派生は、G1で前回の同期元を決めた後に限る（決める手がかりは下の「管理下に入れる」）
3. copierの版を固定し、G1の計画に書く
4. `Preserve` とするルートの `.gitignore`・`README.md` に、今回の配布側の追加・削除・内容変更がない。変更がある場合や、取り込みで派生にないファイルが追加される場合は、手で同期する経路を選ぶ

v1.11.0の時点の配布テンプレートは条件1を満たさない（タグもcopierの設定もない）。条件を満たすかは、preflightで経路を記録するときに確かめる。

**管理下に入れる**（派生に`.copier-answers.yml`がないときだけ。G1の後、事前の確認の前に行う）: 前回の同期元のタグを指定し、既存のファイルをすべて飛ばして、回答ファイルだけを作る。`conflict`と表示された（続けて`skip`と表示される。copier 9.19.1の試作で確かめた）ファイルが、前回の同期元から派生が変えたファイルの一覧になるので、`docs/derived-deviations.md`の記録と照らす。`.copier-answers.yml`だけが増えたことを確かめ、単独でコミットする。

```bash
copier copy --defaults --vcs-ref <前回の同期元のタグ> -s '**' -s '.*' -s '.*/**' <配布テンプレートのURL> .
```

前回の同期元が`不明`の派生では、G1の前に、候補の版ごとにこれを一時の写しで流し、`conflict`の少ない版をG1へ候補として示せる。

**取り込み**: G1の後、事前の確認と、版ごとの移行のうち取り込みの前に行う手順（「v1.11.0への移行」の手順2。移した結果をコミットしておく）を終えてから、今回の同期元のタグを指定して取り込む。置き換え・追加・削除（「v1.11.0への移行」の手順3・4のうちファイルの置き換えと削除）は、取り込みが行う。

```bash
git config merge.conflictStyle diff3
copier update --defaults --vcs-ref <今回の同期元のタグ>
```

- `merge.conflictStyle diff3`を設定すると、衝突に前回の同期元の版も示され、G2の材料になる。
- 衝突（`git status`の未マージのファイル）は`Merge manually`として、G2で裁定する。裁定の前に片方を取らない。
- copierの`_exclude`や`--exclude`で、派生が外したファイルを指定しない。外したことは`docs/derived-deviations.md`の記録だけで表す。試作では、copierは派生で削除したファイルを作り直さなかったが、新しい版でそのファイルが変わった場合は試していないため、事後の確認の5で確かめる。
- `.copier-answers.yml`はcopierの作業用の記録で、`_commit`が次の取り込みの起点になる。前回の同期元とチェックサムの記録の正は、`.platform-harness-source.json`である。copierの管理下の派生を手で同期したときは、同じ同期で`_commit`を今回の同期元のタグへ直す。manifestでは配布物でないpathとして`Preserve`とし、この直しだけを行う。
- 注意（使ってよい条件ではない）。試していないこと: Windowsの改行（`derived-customization.md`の「ハーネスゾーンの同一性の検査」の改行の注意を参照）、`--conflict rej`、新しい版で`uv.lock`が変わる場合。当てはまるときは、G1で手で同期する経路を選ぶか、事後の確認で結果を詳しく見る。

### 任意ワークフローの改名（`steering-lint.yml` → `local-quality-gate.yml`）

品質ゲートの手動ミラーは、以前`.github/workflows/steering-lint.yml`という名前だった。過去の記録にある旧名は、`.github/workflows/local-quality-gate.yml`と同じワークフローを指すものと読み替える。改名を含むreleaseを取り込むときは、次のようにする。

- 旧名の削除、新名の追加、`tests/automation/test_workflow_structure.py`の更新を、**同じ同期**で行う。manifestでは、フェーズ2の改名の規則に従い、旧名を`Replace`、新名を`Add`とし、テストは`Replace`とする。旧名と新名を並存させない（旧名が残ると、更新後のテストが落ちる）。
- 派生で旧名のファイルまたはテストを変えていた場合は、`Merge manually`としてG2で裁定し、変更を新名へ引き継ぐ。
- ワークフローを意図的に外した派生では、新名を追加せず、`Preserve`（ない状態を保つ）とする。記録の対象pathを新名に直す。テストは`Merge manually`とし、旧名がないことの検査を取り込む。

### v1.11.0への移行（v1.10.0以前の派生）

v1.11.0で、`AGENTS.md`と`docs/harness-guide.md`はハーネスゾーンになり、`docs/procedures/tech-stack-switch.md`と、文書の文言を確かめるテストの一部は配布から外れ、ローカル品質ゲートにハーネスゾーンの同一性の検査が加わった。v1.10.0以前の配布物から作った派生、またはそれ以前の版で同期した派生が、v1.11.0以降を初めて取り込むときは、どちらの経路でも同じ同期の中で次の順に行う。何をどこへ移すかは`derived-customization.md`の統合の規則に従い、ここには順序だけを書く。

1. **preflightで確かめる**: 前回の同期元（調べ方はフェーズ0の項目6）に加えて、次を記録する。
   - `.platform-harness-source.json`に`harness_checksums`があるか。なければ、記録を置き換えるまで同一性の検査が落ちる（`derived-customization.md`の「結果と直し方」）。検査も同じ同期で入るため、同期のPRの中で通ればよい
   - これまでの同期で、正典のrelease tagから直接コピーしたことがあるか（過去の展開完了記録で確かめる）。あれば、配布時の変換があるファイル（同期元releaseのmanifestの`transformations`のpath）が、同一性の検査で「変更」になりうる。フェーズ2の規則どおり、配布物の版に戻す
2. **派生の内容を移す**: `AGENTS.md`と`docs/harness-guide.md`に派生が書き足した内容を、統合の規則の旧版の`AGENTS.md`・`docs/harness-guide.md`の行に従って、永続的ドキュメントへ移す。manifestでは、移す節を`Merge manually`とする。移し終えるまで、2つを置き換えない（copierの経路では、取り込みの前に移し終えてコミットする）。
3. **置き換える**: 2つを同期元releaseの配布物の版で置き換える（copierの経路では取り込みが置き換え、衝突はG2で配布物の版を取る）。`docs/derived-deviations.md`に、2つ（またはその節）を対象にした行があれば、内容を移した後で消す（記録の行との優先関係は、統合の規則の前文に従う）。行を残すと、ファイル全体が同一性の検査から外れ続ける（`derived-customization.md`の「差分の記録の読み方」）。
4. **配布から外れたファイルを扱う**: 事前の確認の結果に従い、フェーズ2の「配布から外れたpath」の規則で扱う。`docs/procedures/tech-stack-switch.md`を前提にした記録の行（切り替えのチェックリストの読み替え等）は、消すか、add-feature手順の「プロダクトの道具の導入」への読み替えに直す（理由の列の直し方は`derived-customization.md`の「書式」）。
5. **参照を直す**: 事後の確認の3に加えて、pathを含まない参照も、`docs/derived-deviations.md`の行を含めて探す（3の検索では見つからない）。探す語は、v1.11.0で消えた節の名前と、切り替えのチェックリストへの言及である。
   - `AGENTS.md`: 「プロダクト固有層」（中の「プロダクト固有設定」「永続的ドキュメント一覧」「初回セットアップ」）、「技術スタック固有層」（中の「プロダクトの技術スタック（記入欄）」「プロダクトの確認コマンド（記入欄）」）、「汎用層を更新したとき」（「本書を更新したとき」へ改名）。「記憶層の運用」は節が移っただけで、名前は残る
   - `docs/harness-guide.md`: 「技術スタックを切り替える」（「AGENTS.md のプロダクト固有層をカスタマイズ」は上の語で見つかる）

   `docs/procedures/tech-stack-switch.md`への参照の直し先は、プロダクトの道具の設定なら`docs/procedures/add-feature.md`の「プロダクトの道具の導入」、アプリのテストの置き場（派生の文書に写した規則を含む）なら`AGENTS.md`の「アプリのテストの置き場」でよい。写した規則は、その節の定め（派生の文書に写さない）に従って消して参照にし、派生の決定（例: テストのファイル名の付け方）だけを残す。プロジェクトの文書のそれ以外の直し方は派生が決める。
6. **記録する**: 展開完了記録の「移行」に、移した内容と移し先を書く。台帳の`Decision / next action`に、v1.11.0への移行を行ったことと経路を書く（`Harness generation`と`Strategy`は変えない）。

### v1.12.0 の軽量パス廃止への移行（作業中のステアリングがある派生）

この版で add-feature の軽量パスを廃止し、steering lint は宣言行（`- **軽量パス**: 適用`）を読まない。design.md の欠落を許すのは、complete 相当で完了検査の対象でないステアリングだけである。v1.12.0 より前の派生が v1.12.0 以降を初めて取り込むときは、同じ同期の中で、取り込みの後に次を行う。

1. 派生の`.steering/`の日付付きディレクトリのうち、作業状態が`active`または`paused`で design.md がないものを探す
2. 見つかったものに、テンプレート（`docs/procedures/templates/design.md`）から design.md を足す。決定がなければ「決定事項なし」と書く。足さないと、通常 lint の C1 でローカル品質ゲートが落ちる
3. 完了済みのステアリングと、requirements.md の宣言行・「パス判定」・「使用ハーネス」の欄は直さない（履歴として残す。lint はこれらを読まない）。ただし、design.md のない完了済みのステアリングを完了検査の対象にする場合（`--steering`で明示する、または最新のステアリングとして既定の対象になる場合）は、2と同じく design.md を足す

### Git の除外設定の分離への移行

新しい配布物に `.claude/.gitignore` があり、前回の配布物にはなかったときに行う。前回の同期元が不明なら、入れ子の設定の有無とルートに残る旧規則を調べ、過去の移行記録と照合する。移行済みと確認できなければ、以下の調査で必要な移行を計画する。何を保持・移設するかは、[統合の規則](derived-customization.md#git-の除外設定の分離と初期配布の変更)に従う。

1. **フェーズ1の調査**で、ルートと入れ子の設定、配布終了の差分記録、README の区分を同期manifestへ書く。ルートに移行時の編集が要る場合は、この同期に限り `Merge manually` とし、変更内容を計画で確定する。新しい入れ子の設定は、派生にそのパスがなければ `Add` とする。派生にあれば内容を照合し、G1 で解決できない競合だけを G2 で裁定する。
2. **取り込みには手で同期する経路**を選ぶ。copier では配布から外れたファイルが削除され得るためである。入れ子の設定を先に取り込んでから、ルートの設定と該当する差分記録の行を整理する。
3. **事後の確認**では、先に手順1の manifest と裁定で保持対象を確認し、取り込み前と比較する。ルートの設定と、既存の `docs/derived-deviations.md` を引き継ぎ、計画に沿って手順2で編集した箇所だけが変わったことを差分で確認する。変更を計画していない保持対象は、取り込み前と同じことを確認する。
   - `git check-ignore -q --no-index -- <path>` をパスごとに実行する。除外する作業ファイルやキャッシュ・出力は終了コード0、除外から守るファイル（追跡対象の設定など）と裁定で再包含を保つパスは終了コード1になることを確かめる。再包含を保つパスがなければ該当なしと記録する。設定の出所を調べるときは `-v` を使う。否定パターン（`!`）の一致も表示される。
   - 展開完了記録の「移行」に結果を残す。

### Migrate then sync

`AGENTS.md`を持たない旧世代（旧`CLAUDE.md`を正典とする等）の移行である。`AGENTS.md`を持つ派生の版ごとの移行は、上の小節に従う。

1. 旧正典からプロダクト固有の情報と技術スタック固有の設定を抽出する。
2. 中立`AGENTS.md`を配置し、プロダクトの情報は永続的ドキュメント（概要はPRD）へ、技術スタックは`docs/architecture.md`へ移す。
3. `docs/procedures/`とtemplatesを導入する。
4. 旧ハーネス資産を中立手順を参照する薄いアダプタへ移行する。
5. 必要なClaude / Codex / Kiroアダプタと決定論的品質ゲートを導入する。
6. 新しい正典とアダプタをレビューしてauthority handoffを記録する。
7. handoff後は対象の新`AGENTS.md`とアダプタで残りのtasklistを実行する。

## フェーズ4: 検証とG3対話型受け入れ

1. 対象固有の既存テスト、lint、型検査を実行する。
2. 導入したsteering lint、有料自動化lint、アダプタ構造テスト、ハーネスゾーンの同一性の検査を実行する。
3. docs変更を独立した文脈でレビューし、実装とsteeringの準拠を検証する。
4. アダプタ・権限・hooks・ハーネス設定(MCPサーバーの有効化・許可を含む)の変更についてG3要否と対象ハーネスを確定する。要否は`add-feature.md`ステップ4の基準(判定の軸と、含める / 含めない設定の範囲)で判定する。G3要の場合は人がIDEまたは対話型CLI受け入れを行うが、実施自体はフェーズ5で状態を`complete`へ遷移し候補ゲートと候補コミットを終えた後に行う。
5. GitHub Actions自動runと有料LLM headless mode起動が0件であることを記録する。

1つのハーネスが受け入れ不能でも、別ハーネスの合格で代替しない。能力差、代替した決定論的ゲート、未確認理由を記録する。

## フェーズ5: PR、G4マージ、台帳更新

1. `docs/derived-deviations.md`へG2の裁定を反映したことを確認する。tasklistへ同期元、manifest、bootstrap executor、authority handoff、検証を記録し、全チェック完了後に状態を`complete`へ遷移する。
2. 対象に合わせた`local_quality_gate.py`を単一入口とし、G3不要なら`add-feature.md`ステップ8-A、G3要ならステップ8-Bに従う。後者は候補ゲート → 候補コミット → G3 → `acceptance-record.md`へ記録 → 最終ゲート → 記録コミット → PRの順で行う。状態遷移・ゲート・記録をtasklistのチェックボックスにしない。
3. G4で人がPRをマージする。
4. 必要な対象プロジェクトreleaseを作成する。
5. [platform-harnessの派生プロジェクト台帳](https://github.com/kanan4gh/platform-harness/blob/main/docs/derived-projects.md)を別の台帳更新PRで更新する。

```markdown
## 展開完了記録
- 同期元: platform-harness vX.Y.Z / SHA
- 経路: 手で同期 / copier（版）
- 同期対象: [ファイルとセクション]
- 移行: [版ごとの移行で移した内容と移し先。なければ「なし」]
- 派生固有差分: [保持・手動統合した内容。`docs/derived-deviations.md`へ反映した行]
- bootstrap executor: ...
- authority handoff: commit SHA / 新しい実行ハーネス
- ローカル品質ゲート: [日時、結果]
- 対話型受け入れ: [ハーネス、結果。不要なら理由]
- GitHub Actions自動run: 0件
- 有料LLM headless mode: 0件
- PR / release: URL
```

## Stop条件

次の場合は推測で続行せず、台帳を`on-hold`または`decision-required`として人に判断を求める。

- 対象remote、default branch、同期元release / commitを一意に確定できない。
- remote-tracking refの鮮度を確認できず、安全なbaseを選べない。
- dirty / aheadな唯一のcheckoutしかなく、clean worktree / cloneを準備できない。
- activeな移行PRまたは同じ正典ファイルを変更するfeature branchがあり、G0で処遇を裁定して再preflightを完了していない。
- 派生固有層と正典の境界をG1 / G2で裁定できない。
- 対象固有テストの失敗を、正典による固有設定の上書きでしか解消できない。
