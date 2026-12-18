# 要求内容

## 概要

dev-tasks2-py のハーネスを platform-harness v1.7.0 から v1.13.1 へ同期し、複数版をまたぐ移行手順を検証する。

- **関連Issue**: https://github.com/kanan4gh/dev-tasks2-py/issues/78

## G3受け入れの要否判定

- **G3受け入れ**: 要（計画時の判定）。Claude Code の PostToolUse 通知フックで worktree と steering の選択が変わる。候補の実差分から対象を確定する。

## 展開preflight


- 対象remote: `kanan4gh/dev-tasks2-py`。依頼で明示指定。同期元タグの台帳では `current-neutral / direct-sync`。
- default branch / OID: `main / f5444c63209ab7ab6a5575f73fab61f002684a2c`（PR #77）。GitHub の branch API、fetch 後の `refs/remotes/origin/main`、`FETCH_HEAD`、ローカル `HEAD` が一致。
- remote確認日時・方法: 2026-12-19 06:02 JST 台。GitHub REST API と `git fetch origin main`。作業ブランチ作成前に再確認する。
- archive / template状態: 両方 false。
- local checkout: `/Users/akiraishihara/aiwork/dev-tasks2-py`。登録 worktree はこの通常 checkout のみ。作業領域の直下2階層で同名の別 checkout は見つからず。
- dirty / ahead / behind: 追跡ファイルの変更と通常の未追跡ファイルは0件。ahead 0 / behind 0。無視済みの `.DS_Store`、`.claude/settings.local.json`、`.claude/hooks/state/`、`.claude/worktrees/`、`.venv/`、pytest・Ruff・Python キャッシュがある。パスのみ確認し、通常 checkout の内容を保持する。既存の `.claude/worktrees/` は直下の一覧が空。
- active Issue / PR / branch: open Issue は #25、#29、#70、#74、#76。同期 PR および open PR は0件。#29 は適応度レポートの再計測で、レポートは保持予定。remote の `feature/sync-platform-harness-v1-7-0` は PR #31 のマージ済みの旧ブランチで、HEAD に対する独自コミットは0件。ローカルブランチは main のみ。G0 の阻害要因なし。
- 同期元: `platform-harness v1.13.1 / 02a5f50c4e0180ee9e3fe3b08b6d0b0febcf6ad0`。正典ローカルタグと GitHub のタグが一致。正典タグから同期手順、統合規則、配布手順の公開記録節、ゾーン付き manifest、台帳を確認した。
- 配布元: 公開記録 platform-harness#114（closed）に従い、テンプレート PR #11 のマージコミット `9a6c9dc378b8dba61f73518e2b3aa205a53d5091` を採用する。検証済み配布コミット `73d1387af5746bab8237e0ecfd87025e66e9a93d` はその親。GitHub Git commit API で両者の tree が `15518f5d0518e41c354bccb0ed3ed2c325544a6a` と一致することを確認した。
- 前回の同期元: `platform-harness v1.7.0 / 5b858dcf1641bd39c9716a91b7591584ae582bef`。対象 PR #31（closed / merged、マージ `35349e91336988d06b68e7dca5574f11a56caff4`）、対象の当時の tasklist、正典の台帳が一致。正典タグの blob を直接使った同期であり、現行ベースに `.platform-harness-source.json` および `harness_checksums` はない。
- 実行ハーネス: Codex。現行 Codex アダプタがあるため通常実行者として進める。bootstrap executor と移行時の authority handoff は非該当。モデルは GPT-6.2-Sol（推論 medium）。
- 取り込みの経路: 手で同期。
- 作業隔離: 対象 Issue の作成と基準 OID の再確認後、`/Users/akiraishihara/aiwork/dev-tasks2-py/.claude/worktrees/sync-platform-harness-v1-13-1` に `feature/sync-platform-harness-v1-13-1` の worktree を作成した。開始時の `git status --short --branch` はブランチ名のみ。
- 任意ワークフロー: 旧 `.github/workflows/steering-lint.yml`（ID 345055297）は GitHub API 上 `active`。依頼書の「無効のまま」と実態が異なる。v1.13.1 の外部自動化ポリシーは手動トリガーのみとし、GitHub 上の有効・無効は管理しない。マージ後に `local-quality-gate.yml` が `active` なら、承認を得て無効化する（石原さんの決定）。 G0 時点で状態変更は行っていない。

## 背景

前回の同期は PR #31。v1.13.1 の現行化と、リリース間で変更された配布範囲・移行手順の実地確認を行う。

## 対象

- **要求の出どころ**: Issue #78、上位の同期依頼、platform-harness v1.13.1 の展開・統合手順
- **対象の ID**: なし

## 範囲の差分

- **追加**: 配布資産・出所・チェックサムの同期。該当する版ごとの移行、派生差分の記録、比較と承認の計測。
- **除外**: プロダクトコードとプロダクトテスト、製品バージョンとリリース、上位リポジトリへの書き込み。
- **S-AC1**: 承認された manifest のとおりに同期し、配布の出所と派生差分を記録する。
- **S-AC2**: 移行前18件の限定免除と契約テストを保持し、今回の steering と新たな履歴には現行規則を適用する。
- **S-AC3**: 製品の資産・版・追跡履歴を保持し、除外規則と Python 選択を前後で検証する。
- **S-AC4**: ローカル品質ゲートと承認ゲートを通し、任意ワークフローと外部自動化の結果を記録する。マージ後に `local-quality-gate.yml` が `active` なら、承認を得て無効化する（石原さんの決定）。

## 確認方法

| キー | 確認方法 | 確かめること |
|---|---|---|
| S-AC1 | 自動テスト、文書レビュー | 配布チェックサム、manifest の排他性、削除対象への参照、意図的差分の記録 |
| S-AC2 | 自動テスト | 18名の一致、通常・明示・PR 差分対象ごとの lint、保存した契約テスト |
| S-AC3 | 自動テスト、エージェントの実機操作 | 保持パスの差分、パス別の除外、Python の選択結果 |
| S-AC4 | 自動テスト、人の確認 | 品質ゲート、ワークフロー構造、マージ後の無効状態と必要時の無効化承認、Claude Code の対話受け入れ |
