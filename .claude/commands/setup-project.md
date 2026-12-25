---
description: 初回セットアップ: 6つの永続ドキュメントを対話的に作成する
---

# 初回プロジェクトセットアップ（Claude Code）

**開始前に [`docs/procedures/setup-project.md`](../../docs/procedures/setup-project.md) の全文を Read で読み、作業単位・ステップ0〜7・承認と訂正の規則・完了条件に従う。** 読込が途中で切れたら残りも読み、会話の要約後は再開する箇所の手順を読み直す。

- **ステップ0の前**: `Glob` で `docs/ideas/` の Markdown の有無を読み取り確認し、既存の入力か聞き取りで始めるかを伝える。ステップ0で `EnterWorktree` は使わない。
- **ステップ1〜6**: 各ステップで共通手順の表の作成ガイドを `Skill` でロードする（`prd-writing`、`functional-design`、`architecture-design`、`repository-structure`、`development-guidelines`、`glossary-creation`）。
- **文書ごとの承認**: `AskUserQuestion` で共通手順の選択肢を示す。承認して次へを推奨にし、ステップ1の PRD にはスキップを出さない。回答を待ってから共通手順に従う。
- **承認済み文書の訂正**: 訂正前の確認は `AskUserQuestion` で共通手順の選択肢を示して回答を待つ。
- **ステップ7の外部書き込み**: 品質ゲートは `Bash` で実行し、push と PR 作成の前の確認は `AskUserQuestion` を使う。明示的な承認後に `Bash` で push と `gh pr create` を行い、ツールの権限確認に従う。
- `AskUserQuestion` が使えない場合は各確認の選択肢をテキストで提示し、回答を待つ。
