# プロダクトの道具の導入

読むときの条件は、add-feature 手順の[「プロダクトの道具の導入」](add-feature.md#プロダクトの道具の導入)にある。

技術スタックの切り替えを独立の作業にしない。プロダクトの技術スタックの正は `docs/architecture.md` であり、setup-project の後は、プロダクトの道具を**初めて必要とする機能の作業**に、その設定を含める。技術スタックを変えたときも、その変更を使う機能の作業で直す。使うコードと一緒に入れれば、その時点で決まっている内容だけを書ける。

その機能に要るものだけを、add-feature 手順ステップ4の計画の変更対象に含める。

| 対象 | 変える内容 |
|---|---|
| `pyproject.toml` | `[project]` の `name`・`description`。Python のアプリなら、アプリのコードのディレクトリ(例: `src`)を `[tool.basedpyright]` の `include` へ足し、パッケージにするなら `[build-system]` を足す(ruff は `*.py` を対象にするため追加は要らない)。変えたら `uv lock`。Python 以外のアプリのコードは各言語の道具で検査し、ここへは足さない。ハーネスの dev 依存は消さない |
| プロダクトの設定ファイル | 依存定義・リンター・テストの設定(例: `package.json`、`tsconfig.json`) |
| `.gitignore` | プロダクトが生成するファイル(データ・ビルド成果物等)の除外 |
| `README.md` | 配布物の雛形の文面を書き換える。名前・概要(PRD の概要に合わせる)は最初の機能の作業で、セットアップ・使い方はそれを決める機能(プロダクトの道具を初めて入れる機能)の作業で書く。setup-project では書き換えない(セットアップと使い方は、道具が決まってから書けるため)。以後は、セットアップや使い方を変える機能の作業で直す |
| `.devcontainer/` | プロダクトの言語・インフラに要る feature・マウント・環境変数・拡張・インストール。ハーネスの道具(uv・ruff・basedpyright)の導入は残す |
| `.mcp.json.example`(使うなら `.mcp.json`) | プロダクトの技術スタックに合う MCP サーバー。ハーネス設定での有効化・許可を変えるときは、add-feature 手順ステップ4の「ハーネスの設定を変える機能」に従う |
| `docs/development-guidelines.md` | プロダクトの確認コマンド(ローカル品質ゲートに含まれない検査。例: `npm test`)。add-feature 手順の段1で実行する |

- Python のアプリのテストの置き場は、AGENTS.md の「アプリのテストの置き場」に従う
- 配布物を外したり変えたりしたときの記録は、`docs/procedures/derived-customization.md` の基準に従う(上の `pyproject.toml` の `name`・`description`・`include` の変更は記録しない)
