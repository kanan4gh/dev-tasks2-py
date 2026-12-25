# 正典からの意図的な差分

差分の扱いは [派生での統合の規則](procedures/derived-customization.md#差分の記録)を参照。

## 差分の一覧

| 対象 | 種類 | 内容 | 理由 | 同期時の分類 | 記録 |
|---|---|---|---|---|---|
| `scripts/steering_lint.py` | 変更 | 移行前18ステアリングを名前で限定列挙し、通常検査を免除する | 適応度計測で使う旧形式の履歴を維持する。完了対象には完了規則を適用する | Merge manually | #26、#31、#78、#80 |
| `.devcontainer/devcontainer.json` | 変更 | AWS Profile と Obsidian のマウントを含む | 任意のコンテナ環境で既存の作業環境を使う | Preserve | #78 |
| `.devcontainer/postCreate.sh` | 変更 | AWS CLI v2 を手動導入する | 既存のコンテナ環境を再現する | Preserve | #78 |
| `.mcp.json.example` | 変更 | AWS MCP サーバーのサンプルを含む | 既存のプロダクト向け設定例を保持する | Preserve | #78 |
| `pyproject.toml` の Ruff 設定 | 変更 | lint の選択ルールを E4、E7、E9、F に固定し、対象は `extend-include` で足す | 正典の E、F、I を選ぶと、既存のプロダクトのコードに行の長さと import の並びの直しが要る | Merge manually | #78、#80 |
| `pyproject.toml` の basedpyright 設定 | 変更 | 追加探索パスに `tests/procedures` を足す | 文書の現行化テストが共通部品 `_doc_currency.py` を読み込む | Merge manually | #78、#80 |
| `pyproject.toml` の pytest 設定と開発依存 | 変更 | httpx の非推奨の警告を1つ除外し、`pytest-cov` を足す | Web のテストの警告だけのために依存を増やさない。カバレッジを計測する | Merge manually | #80 |
