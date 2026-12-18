---
name: add-feature
description: 新機能をスペック駆動開発(SDD)フローで実装する。「add-featureを実行して」「新機能を追加して」「〜機能を実装して」と依頼されたときに使う。バグ修正や既存機能の変更にも適用できる。ドキュメントの編集だけの依頼には使わない。
---

# 新機能の追加ワークフロー(Codexアダプタ)

**手順の正は `docs/procedures/add-feature.md`(ハーネス中立の手順書)にある。必ず読み込み、ステップ0〜8と完了条件に従うこと。**

## Codex 固有の注記(手順書の抽象記述への割当)

- **ステップ4のsteering手順**: `.agents/skills/steering/`(=`docs/procedures/steering.md`)を使う
- **ステップ4.5の承認ゲート**: テキスト方式(選択肢[承認して実装開始/修正を指示する/中止する]を明示して回答を待つ)
- **ステップ6・段1の検証コマンド**: AGENTS.md の「ハーネスの必須コマンド」と、`docs/development-guidelines.md` にプロダクトの確認コマンドがあればそれを使う
- **ステップ6・段3のコードレビュー**: 親の会話を引き継がない独立したサブエージェントに委譲する。[手順書の段3](../../../docs/procedures/add-feature.md#段3-コードレビュー)が定めるPRのbaseからの差分を渡す。コミット前の変更と新規ファイルも差分に含める
- **ステップ6・段4のスペック準拠検証**: `.codex/agents/implementation-validator.toml` のサブエージェントに委譲する。手順書ステップ4の対象文書(スキルを含む)を変更した場合の文書レビュー(確認方法を「文書レビュー」とした受け入れ条件の判定を含む)は `.codex/agents/doc-reviewer.toml` に委譲する
- **ステップ8-Aの最終品質ゲート**: 振り返り・docs更新と`complete`遷移を終えた後、AGENTS.md の「ハーネスの必須コマンド」の単一ゲートコマンドを1回実行して全緑にする
- **ステップ8-BのG3受け入れ**: ステップ4で「要」と判定した場合のみ実行する。Codex IDEまたは対話型CLIで `docs/procedures/harness-acceptance.md` の Codex 節を実施し、候補ゲート → 候補コミット → G3 → `acceptance-record.md` へ記録 → 最終ゲート再実行 → 記録コミット → PR の順序を守る。非対話LLM実行を代替手段にしない
- **ステップ0の作業ツリー分離**: [手順書のステップ0](../../../docs/procedures/add-feature.md#ステップ0-作業の隔離)の `git worktree` を使う。`.git` の書き込み承認は [Codex のサンドボックスと承認](../../../.codex/README.md#サンドボックスと承認)を参照する
- 実装ループ中のリマインド機構とStopフックはない。tasklist.mdの更新と明示的な状態遷移を自律的に徹底する
