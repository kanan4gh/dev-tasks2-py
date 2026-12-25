# 派生プロジェクトのオンデマンド展開手順

リリース済みplatform-harness正典を、ユーザーが指定した1つの派生プロジェクトへ安全に展開する手順である。候補と状態は [platform-harnessの派生プロジェクト台帳](https://github.com/kanan4gh/platform-harness/blob/main/docs/derived-projects.md) で管理する。

## 原則

- 展開単位は`1 platform-harness release × 1 GitHub remote × 1 feature branch × 1 PR`とする。
- 台帳登録だけで展開を開始しない。G0でユーザーが対象remoteを指定する。
- 対象リポジトリ内に独立Issue・steering・feature branchを作り、実行・承認・履歴を対象remoteへ閉じ込める。
- dirtyな既存checkoutを清掃・stash・上書きして移行を始めない。最新baseからclean worktreeまたはclean cloneを用意する。
- プロダクトの情報と技術スタック（永続的ドキュメント）、ハーネス固有差分を正典コピーで暗黙に上書きしない。platform-harnessのdevcontainer（中立な既定）を使う場合も派生固有の設定を統合する。
- 展開や人の確認で、GitHub Actions の自動runと従量課金型headless modeを使わない。同期 CLI はローカルの配布物を比較する。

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
| G4 マージ | PRをレビューしてマージ | ローカル品質ゲート、差分、人の確認が必要な項目 |

G2はG1で裁定できなかった実競合がある場合だけ停止する。競合がなければ、G1で承認されたtasklist完了まで自動継続する。

G3 は正典の対話型受け入れの名前であり、派生の同期では行わないため欠番とする。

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
   - 前回と今回の同期元releaseに対応する配布物のcommitは、platform-harnessの公開記録（置き場は[platform-harnessの配布手順](https://github.com/kanan4gh/platform-harness/blob/main/docs/procedures/template-distribution.md)の「公開記録」）の`template commit / PR`の行から、同節の規則に従って選ぶ。公開記録そのものが見つからない場合は、配布テンプレートの履歴で、`.platform-harness-source.json`の`source_tag`がそのreleaseになったcommitを探す。前回の同期元が確定していて、その配布物を確認できない場合は、前回の正典のタグとコミットを調査の基準として記録する。調べ方はフェーズ3の「事前の確認と手動経路」に従う。
7. clean worktreeまたはclean cloneの方式と予定pathを記録する。branch付き作業場所は、阻害要因の解消とbase OIDの再確認後、対象側Issueを作成してから確保する。

activeな移行PRや同じ正典ファイルを変更するbranchがある場合、対象を`on-hold`としてG1へ進まない。G0で既存PRをマージする、破棄する、新移行へ引き継ぐ、のいずれかを人が裁定し、阻害要因の解消とbase OIDを再preflightで確認してから対象側Issueを開始する。引継ぎを選んだ後のファイル単位の統合方法だけをG2で裁定する。

### Preflight記録

同期用の`requirements.md`を作るときに、「概要」の後へ次の「展開preflight」節を足して記録する。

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
- 前回の同期元: platform-harness vX.Y.Z / SHA（確定できなければ「不明」。配布物を確認できない場合は調査の基準を併記）
- bootstrap executor: Claude Code / Codex / Kiro / other
- 取り込みの経路: 同期 CLI / 手で同期と、その根拠（フェーズ3）
- 作業隔離: worktreeまたはclean cloneの方式と予定path（作成後に確定pathを記録）
```

## フェーズ1: 対象側SDDとG1計画承認

1. 対象側で同期 Issue と `feature/sync-platform-harness-vX-Y-Z` を作り、clean な作業場所で requirements / design / tasklist を作る。
2. 対象側の `docs/derived-deviations.md` と**同期元release版**の`docs/procedures/derived-customization.md`の「想定済みの差分」を読む。記録がなければ台帳の `Local caution`、展開完了記録、配布物との差分から候補を集める。前回の同期元が v1.15.0 より前、または不明・未展開の派生は、v1.15.0 のタグの[展開手順](https://github.com/kanan4gh/platform-harness/blob/v1.15.0/docs/procedures/derived-project-rollout.md)のフェーズ3にある改名と移行の節と、[カスタマイズ手順](https://github.com/kanan4gh/platform-harness/blob/v1.15.0/docs/procedures/derived-customization.md)の「差分の記録」にある移行の規則も読み、移行に当たる所では今回の版の手順書より優先する。v1.15.0 より後の版ごとの作業は、手順書ではなく各[リリースノート](https://github.com/kanan4gh/platform-harness/releases)に書くため、前回の次の版（不明・未展開なら v1.15.0）から今回の版まで、すべてのノートを読む（食い違えば新しい版に従う）。
3. フェーズ3の経路に従って、前回配布物からの派生側の変更と、新旧配布物を比べた正典側の更新を調べる。使い捨ての複製（push せず、取り込みにも使わない）で同期を適用し（裁定は案で埋める）、テスト・steering lint・「取り込みの事後の確認」の参照の検索まで動かして、要る直しを洗い出す。手動経路ではできる範囲で行い、試せなかった所を計画に書く。フェーズ2の同期manifest、版ごとの作業、要る直し、bootstrap executor、authority handoff、設定の人の確認の対象（フェーズ4の4）を計画に記録する。
4. G1 で人が計画を承認した後、取り込みに進む。

## フェーズ2: 同期manifestとG2競合裁定

CLI の Markdown 要約を、次の分類の同期manifestに反映する。手で同期する場合も同じ分類を使う。

| 分類 | 記録する内容 |
|---|---|
| Preserve | 派生固有のパス・内容・保持理由。配布側が変わった場合はその差分 |
| Replace from canonical | 置換元の配布パス。削除・改名・配布終了の場合は消すパスと理由 |
| Add from canonical | 追加元の配布パス |
| Merge manually | 競合箇所、選択肢、G1 または G2 の裁定 |
| Exclude | 実行時の状態・キャッシュ・再生成物・重複コピー・正典専用ファイル。秘密情報は記録しない |

- 各パスや文書の節は1分類に置く。親ディレクトリをまとめる場合は例外の子パスを明記し、外したパスを復活させない。
- 置換・追加の内容は同期元releaseの配布コミット（または同期元release tagから生成した配布物）を使い、出所を記録する。ゾーンは正典タグの manifest を参照する。変換後の配布物とタグのファイルは異なる場合がある。
- G1 で決めていない競合は、G2 で人が保持・置換・統合を裁定する。承認済みの計画を実質的に変える場合は理由を design / tasklist に残して再承認を得る。
- `.platform-harness-source.json` は同期元releaseの配布版に置き換える。派生側の値を編集しない。
- 実行時の状態（例 `.claude/hooks/state/`、`.kiro/hooks/state/`）、テスト出力・キャッシュ、再生成できる devcontainer のロックは取り込まない。

### 派生固有差分の記録の使い方

- 差分記録の判断を [ゾーンの初期案](derived-customization.md#想定済みの差分) より優先する。派生版を維持するプロジェクトゾーンのファイルも、配布側が変わった場合は差分を示す。
- 記録した除外は復活させない。配布変更と競合し、G1 で決めていない扱いは G2 で裁定する。意図した差分か取り込み漏れかを判断できない変更も裁定に出す。
- 配布されたことのない `src/` や `tests/app/` などは Preserve で、差分記録や G2 は不要。記録の更新は [書式](derived-customization.md#書式) に従い、同期と同じ PR で行う。

## フェーズ3: 取り込み（直接同期または移行）

通常は同期 CLI を使う。前回の同期元が不明、前回の配布物を確認できない、旧・新版の manifest が schema 2 より前、チェックサム記録がない、旧世代の派生（フェーズ1の2の移行の節に従う）、対応する CLI を用意できない場合は下の手動経路を使う。出所の改変や曖昧なゾーン、危険なパスで CLI が停止した場合は、原因を解決して計画を確かめ直す。

### 同期 CLI

同期元の platform-harness リリースタグをローカルに checkout し、その `scripts/sync_derived_project.py` を呼ぶ。CLI を同梱する以前の版を扱う場合は対応する固定版の正典 checkout から呼び、入力した旧・新の正典タグの manifest を使う。正典クローンには前回・今回のタグを用意する。配布物に CLI は含まれない。Python と Git で動作する。

以下の変数は、それぞれ正典・派生・配布テンプレートのローカル作業場所と preflight で確定した配布コミット、派生の外にある記録用ディレクトリを指す。CLI の版を別に固定する場合は `sync_tool` をその checkout のスクリプトに向ける。

```bash
sync_tool="$canonical_checkout/scripts/sync_derived_project.py"
python3 "$sync_tool" plan "$project_checkout" "$template_checkout" "$canonical_checkout" "$old_distribution" "$new_distribution" > "$artifact_dir/plan.json"
python3 "$sync_tool" summary --plan "$artifact_dir/plan.json" > "$artifact_dir/summary.md"
```

G1 前に要約の件数・理由・差分を確認する。G1 で決められなかった裁定だけを G2 に出す。裁定があるときは、各 `choices` の `take` に `derived`（派生版）、`distribution`（配布版）、`merged`（統合版）から選んで記入する。`merged` は同じ項目に `"file": "merged.toml"` のように入力する。差分記録も更新する場合は最上位に `"deviations": {"file": "derived-deviations.md"}` を加える。パスは下書きからの相対パスで指定し、確定裁定も下書きと同じディレクトリに保存する。

```bash
python3 "$sync_tool" decisions-template --plan "$artifact_dir/plan.json" > "$artifact_dir/decisions-draft.json"
python3 "$sync_tool" seal-decisions --plan "$artifact_dir/plan.json" --draft "$artifact_dir/decisions-draft.json" > "$artifact_dir/decisions.json"
```

```bash
python3 "$sync_tool" apply "$project_checkout" "$template_checkout" "$canonical_checkout" "$old_distribution" "$new_distribution" --plan "$artifact_dir/plan.json"
```

裁定がある場合は適用時に `--decisions "$artifact_dir/decisions.json"` を加える。隔離した作業場所で1つだけ適用し、その間の編集や Git 操作を避ける。日付付きステアリングの変更と同期対象外だけのコミットは計画を再利用できる。同期入力が変わる、裁定が不足する、同期の差分と区別できない未コミットの変更がある場合は停止する。追加先が Git の除外設定に当たる場合も、設定と計画を確かめ直す。適用結果と出所、CLI 3ファイルの SHA-256 を記録する。

### 事前の確認と手動経路

- 前回と今回の配布物を確認できる場合は、両者の追加・変更・削除（改名の旧パス、配布終了を含む）と、派生の前回配布物からの変更を分ける。比較には preflight 時点の版を使い、派生の base OID が計画作成後に変わったら再調査する。削除候補は次の要領で調べる。

  ```bash
  git -C "$template_checkout" diff --name-status --no-renames "$old_distribution" "$new_distribution"
  git -C "$template_checkout" show "$old_distribution:$relative_path" | cmp - "$relative_path"
  ```

  2行目は派生の clean checkout で対象パスごとに実行する。差分一覧の削除には改名の旧パスも含まれる。
- 前回の版だけが既知なら、正典タグの差分や展開記録から候補を絞る。前回が不明なら、今回の manifest の `include_paths` にない正典由来のファイルも調べる。タグと配布物の違いを考慮し、取り込んだか、派生で変えたかが判定できない候補は根拠とともに `Merge manually` に置く。ゾーン宣言のない旧版ではパスごとに分類して G1 で確認する。
- 配布側で削除・改名・配布終了となったパスは、派生未変更なら削除の候補、派生で変更済みなら裁定にする。例外の派生固有記録・引き継ぐファイルは [統合の規則](derived-customization.md#派生の内容を守るファイル) に従う。改名なら、派生の変更・除外を新しいパスへ引き継ぎ、記録の対象も直す。消すテストのうち、派生に要る確認は `tests/app/` へ移す。削除を決めたパスの差分記録も整理する。
- G1 / G2 の決定に従って manifest の範囲を取り込む。対象ファイルが派生・旧配布・新配布のすべてにあれば3者で統合する（例 `git merge-file <派生のファイル> <前回の版> <今回の版>`。派生のファイルに書き込む）。前回の配布物またはそのファイルがなければ今回の配布物と派生の版を比較する。派生の永続文書と固有設定を保持する。出所は配布版を使用する。
- `.python-version` と `uv.lock` の変更は、G1 前に [統合の規則](derived-customization.md#想定済みの差分) に照らし、統合後の実行要件とロックの作り直しを計画に記録する。

### 取り込みの事後の確認

1. 衝突の印が残っていない（`git grep -n --untracked -e '^<<<<<<< ' -e '^>>>>>>> '`）。削除を決めたパス・記録で外したファイルが復活していない。
2. `python3 scripts/harness_checksum_lint.py` を実行する。コピー漏れは今回の配布版へ戻し、裁定で残した差分は記録を確認する。
3. 実際に消した旧パス（削除・改名・配布終了）と、リリースノートにある消えた節の名前・用語への参照を、`git grep -n --untracked -F -e '<旧pathか語>' -- . ':!.steering'` で探して直す。派生が書いたテストも対象にする。移行の説明と旧パスの不存在を確かめるテストは残す。同期でなくなったフォルダーは、派生の文書でフォルダー名だけを並べた記述も探して直す。
4. `.python-version` と `uv.lock` は [派生での統合の規則](derived-customization.md#想定済みの差分) に照らす。指定を追加・変更したら `uv python find --system --no-python-downloads --show-version` で選ばれる版を確認する。指定の効力は仮想環境や明示指定がなく `requires-python` が同じ環境で、指定の有無を比較する。必要に応じてシステムの互換版の探索順を変え、効力を判定できない場合は選ばれた版と未確認の理由を記録する。

## フェーズ4: 検証

1. 対象固有の既存テスト、lint、型検査を実行する。
2. 導入したsteering lint、アダプタ構造テスト、ハーネスゾーンの同一性の検査を実行する。派生の版か統合版を残した道具は、`derived-customization.md`の「判断基準」の1に従ってテストする。
3. add-feature手順ステップ6の段3・段4を行う。配布物と同一だと機械的に確かめたファイルは、段3のコードレビューの対象と、段4の文書レビューの対象から外せる。
   - 同一の確かめ方: `.platform-harness-source.json`が今回の配布物と`cmp`で一致することを先に確かめる。そのうえで、ハーネスゾーンは`harness_checksum_lint.py`の成功（記録で除外されたファイルを除く）、ほかのファイルは今回の配布物との`cmp`の一致とする
   - 対象にするもの: 手で直したファイル、裁定で残した・統合したファイル、派生が足したファイル。1つもなければ、段3は「対象なし」と記録する
   - 段4では、同期manifestと実際の変更（削除と実行権限の変更を含む）が一致することを、外したファイルも含めて確かめる
4. 設定の人の確認の対象が、変更の実物と合うことを確かめる。3で配布物と同一だと確かめたものは、正典の受け入れで済んでいるため要らない。次のものは、add-feature手順の「ハーネスの設定を変える機能」に従ってPR本文に載せ、G4の前に人が見る。
   - 統合した、または配布版の変更に対して派生の版を残した設定
   - 同期元のリリースノートに「G3 未実施」とある、派生で使っているハーネスの設定（配布物と同一でも見る）
5. GitHub Actions自動runと有料LLM headless mode起動が0件であることを記録する。

## フェーズ5: PR、G4マージ、台帳更新

1. `docs/derived-deviations.md`へG2の裁定を反映したことを確認する。tasklistへ同期元、manifest、bootstrap executor、authority handoff、検証を記録し、全チェック完了後に状態を`complete`へ遷移する。
2. 対象に合わせた`local_quality_gate.py`を単一入口とし、`add-feature.md`ステップ8を行う。状態遷移・ゲートをtasklistのチェックボックスにしない。
3. G4で人がPRをマージする。フックの登録や実装が変わる同期では、通常 checkout の更新後も、そこで継続中のセッションで更新前のフックのエラーが出ることがある。同期の記録を保存してから通常 checkout を更新し、そこで動いているエージェントのセッションを終了して開き直す。
4. 必要な対象プロジェクトreleaseを作成する。
5. [platform-harnessの派生プロジェクト台帳](https://github.com/kanan4gh/platform-harness/blob/main/docs/derived-projects.md)を別の台帳更新PRで更新する。

```markdown
## 展開完了記録
- 同期元: platform-harness vX.Y.Z / SHA
- 経路: 同期 CLI / 手で同期
- CLI の正典タグ・commit / 計画 ID / 本体と読取スクリプト2本の SHA-256: ...
- 配布コミット: 前回 / 今回
- 同期対象: [ファイルとセクション]
- 移行: [版ごとの作業で移した内容と移し先。なければ「なし」]
- 派生固有差分: [保持・手動統合した内容。`docs/derived-deviations.md`へ反映した行]
- bootstrap executor: ...
- authority handoff: commit SHA / 新しい実行ハーネス
- ローカル品質ゲート: [日時、結果]
- 設定の人の確認: [ハーネス、見た設定、権限モード、結果。対象がなければ「対象なし」]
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
