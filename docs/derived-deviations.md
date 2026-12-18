# 正典からの意図的な差分

差分の扱いは [派生での統合の規則](procedures/derived-customization.md#差分の記録)を参照。

## 差分の一覧

| 対象 | 種類 | 内容 | 理由 | 同期時の分類 | 記録 |
|---|---|---|---|---|---|
| `scripts/steering_lint.py` | 変更 | 移行前18ステアリングを名前で限定列挙し、通常検査を免除する | 適応度計測で使う旧形式の履歴を維持する。完了対象には完了規則を適用する | Merge manually | #26、#31、#78 |
| `.devcontainer/devcontainer.json` | 変更 | AWS Profile と Obsidian のマウントを含む | 任意のコンテナ環境で既存の作業環境を使う | Preserve | #78 |
| `.devcontainer/postCreate.sh` | 変更 | AWS CLI v2 を手動導入する | 既存のコンテナ環境を再現する | Preserve | #78 |
| `.mcp.json.example` | 変更 | AWS MCP サーバーのサンプルを含む | 既存のプロダクト向け設定例を保持する | Preserve | #78 |
| `pyproject.toml` の Ruff 設定 | 変更 | lint の選択ルールを E4、E7、E9、F に固定する | Ruff 既定の版差からプロダクトの検査範囲を切り離す | Merge manually | #78 |
| `pyproject.toml` の basedpyright 設定 | 変更 | standard モードと手順テストの追加探索パスを設定する | 動的ロードの型検査と既存テストのモジュール解決を維持する | Merge manually | #78 |
