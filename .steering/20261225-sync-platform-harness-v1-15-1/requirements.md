# 要求内容

## 概要

dev-tasks2-py のハーネスを platform-harness v1.13.1 から v1.15.1 へ、同期 CLI で同期する。

- **関連Issue**: https://github.com/kanan4gh/dev-tasks2-py/issues/80

## 展開preflight

- 対象remote: `kanan4gh/dev-tasks2-py`（依頼書で指定）
- default branch / OID: `main` / `229e1545de3c635e88669c45077a757ed835f1e2`（PR #79 のマージ）
- remote確認日時・方法: 2026-12-25 13:17 JST に `git fetch origin`。Issue の作成の直前（13:19）に再度 fetch し、同じ OID を確認
- archive / template状態: どちらも false
- local checkout: `/Users/akiraishihara/aiwork/dev-tasks2-py`。`~/aiwork` の下に同じ remote の別 checkout はない
- dirty / ahead / behind: 変更・未追跡ファイル・stash は0件。ahead 0 / behind 0。無視済みはキャッシュ、`.venv/`、`.DS_Store`、`.claude/settings.local.json`、`.claude/hooks/state/`
- active Issue / PR / branch: open PR は0件。open Issue は #25、#29、#70、#74、#76 と今回の #80 で、競合なし。`origin/feature/sync-platform-harness-v1-7-0`（`2d61816`）は PR #31 でマージ済み、独自のコミット0件。触らない
- 同期元: platform-harness v1.15.1 / `89b246973c22734eed8b63cdfe31914ccb85cdb8`。配布コミットは公開記録 platform-harness#136 の `5a6fe779794e89ee742a5c75b2a1c95025e07de8`
- 前回の同期元: platform-harness v1.13.1 / `02a5f50c4e0180ee9e3fe3b08b6d0b0febcf6ad0`。配布コミットは公開記録 platform-harness#114 の `9a6c9dc378b8dba61f73518e2b3aa205a53d5091`。派生の出所の記録がこの配布版とバイト単位で一致
- bootstrap executor: 非該当。既存のアダプタがあるため、通常実行者の Claude Code で行う
- 取り込みの経路: 同期 CLI。前回と今回の配布物を確認でき、チェックサムの記録もある
- 作業隔離: `/Users/akiraishihara/aiwork/dev-tasks2-py/.claude/worktrees/sync-platform-harness-v1-15-1`（上の OID から `git worktree add` で作成）

## 背景

v1.15.1 の手順書は、計画の承認の前に使い捨ての複製で同期を試し、版ごとの作業をリリースノートからたどる形になった。現行化とあわせて、この形を実際の派生で初めて使う。

## 対象

- **要求の出どころ**: Issue #80、上位の同期依頼書、platform-harness v1.15.1 の展開手順と統合規則、v1.15.0 のタグの移行の節、v1.13.2〜v1.15.1 のリリースノート
- **対象の ID**: なし

## 範囲の差分

- **追加**: 配布物の同期、消えたファイル・節・用語への参照の直し、差分の記録の見直し、同期の手間の計測。G1 で、型検査のコマンドの直し（`README.md`、`docs/architecture.md`）、派生の手順書のテストの廃止、`docs/ideas/` にある正典の写し5件の削除を足した
- **除外**: `src/`、アプリの版、過去のステアリング、プロダクトのテストの変更。プロダクトのリリース。platform-harness と配布テンプレートの変更
- **今回だけの条件**:
  - **S-AC1**: 取り込んだ内容が v1.15.1 の配布物と一致し、残した差分が `docs/derived-deviations.md` に記録されている
  - **S-AC2**: 旧形式18件の免除が、統合後も18件だけに効き、完了対象と新しいステアリングには効かない
  - **S-AC3**: 派生の文書とテストに、消えたファイル・節・用語への参照が残っていない（移行の説明、過去のステアリングと `reports/` の過去の記録を除く）
  - **S-AC4**: 除外した範囲のファイルが変わっていない
  - **S-AC5**: ローカル品質ゲートに合格し、GitHub Actions の実行と従量課金の headless mode の起動が0件である

## 確認方法

| キー | 確認方法 | 確かめること |
|---|---|---|
| S-AC1 | 自動テスト、文書レビュー | 出所の記録の `cmp`、`harness_checksum_lint.py`、ほかの置換・追加ファイルの `cmp`、同期 manifest と実際の変更の一致。記録の7行が実物の差分と合うか |
| S-AC2 | 自動テスト、エージェントの実機操作 | 正典のタグの道具のテスト、`tests/lint/test_legacy_grandfather.py`、一時リポジトリでの免除する場合・しない場合の実行 |
| S-AC3 | 自動テスト、文書レビュー | `tests/procedures/`、旧パス・ファイル名・節名・用語の検索、文書の説明が今の構成と合うか |
| S-AC4 | 自動テスト | base との差分に、除外したパスがないこと |
| S-AC5 | 自動テスト | 最終の `local_quality_gate.py`、Actions の実行の一覧 |
