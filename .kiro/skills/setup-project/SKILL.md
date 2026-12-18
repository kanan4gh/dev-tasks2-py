---
name: setup-project
description: テンプレート複製直後に6つの永続ドキュメントを対話的に作成してプロジェクトを初期化する。「setup-projectを実行して」と依頼されたときに使う。
---

# 初回プロジェクトセットアップ（Kiroアダプタ）

**手順の正は `docs/procedures/setup-project.md` にある。必ず全文を読み、手順書の全体（作業単位（ブランチ・コミット・PR）、ステップ0〜7、文書ごとの承認ゲート、承認済みドキュメントの訂正）に従うこと。**

## Kiro固有の割当

- 文書作成後の承認、承認済み文書の訂正、push・PR 作成前の確認はテキストで行い、共通手順が各場面で定める選択肢を提示して回答を待つ
- 作成ガイドは現時点では`.claude/skills/`配下のprd-writing / functional-design / architecture-design / repository-structure / development-guidelines / glossary-creationにある。内容は中立なので、各SKILL.md・guide.md・template.mdを読んで使用する
- ルート`AGENTS.md`の推奨セット（文書の名前と置き場）に従って文書を作る。プロダクトの情報は`AGENTS.md`に書かず、各文書（概要はPRD）に書く
