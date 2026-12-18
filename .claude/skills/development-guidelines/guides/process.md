# プロセスガイド (Process Guide)

> **技術スタックについて**: 本ガイドのコード例・ファイル名・ツール名は、TypeScript(Node.js)のプロジェクトを例にしている。既定の技術スタックではない。プロジェクトの技術スタック(`docs/architecture.md`)に合わせて読み替える。

## 基本原則

### 1. 具体例を豊富に含める

抽象的なルールだけでなく、具体的なコード例を提示します。

**悪い例**:
```
変数名は分かりやすくすること
```

**良い例**:
```typescript
// ✅ 良い例: 役割が明確
const userAuthentication = new UserAuthenticationService();
const taskRepository = new TaskRepository();

// ❌ 悪い例: 曖昧
const auth = new Service();
const repo = new Repository();
```

### 2. 理由を説明する

「なぜそうするのか」を明確にします。

**例**:
```
## エラーを無視しない

理由: エラーを無視すると、問題の原因究明が困難になります。
予期されるエラーは適切に処理し、予期しないエラーは上位に伝播させて
ログに記録できるようにします。
```

### 3. 測定可能な基準を設定

曖昧な表現を避け、具体的な数値を示します。

**悪い例**:
```
コードカバレッジは高く保つこと
```

**良い例**:
```
コードカバレッジ目標:
- ユニットテスト: 80%以上
- 統合テスト: 60%以上
- E2Eテスト: 主要フロー100%
```

## Git運用ルール

**規範の優先**: ブランチ・PR・品質確認の運用は、プロジェクトの `AGENTS.md`(SDDプロセス正典)と、それが参照する規範(外部自動化ポリシー等)が定める。本ガイドの記述がそれらと食い違う場合は、`AGENTS.md` を優先する。

### ブランチ戦略（作業ブランチ + PR → main）

**ブランチ構成**:
```
main (リリース可能な状態を常に保つ)
├── feature/* (新機能開発)
├── fix/* (バグ修正)
└── refactor/*、docs/*、chore/* (その他の作業)
```

**運用ルール**:
- **main**: リリース可能な状態を保つ。リリースはmainからタグを付けて行う
- **作業ブランチ**: 最新のmainから作業単位ごとに作成し、作業完了後にPRでmainへマージする
- **mainへ直接コミットしない**: 機能実装の変更は必ず作業ブランチとPRを経る
- **PR前の品質確認**: ローカル品質ゲート(後述の「品質チェックの自動化」)を全緑にしてからPRを作成する
- **マージ方針**: squash merge または merge commit をプロジェクトで1つに決める

**より複雑なブランチモデルが必要になった場合**: 統合用ブランチやリリース用ブランチを置くモデルは、本ガイドで上書きして導入しない。先に `AGENTS.md` の規範を改め、本ガイドに基づく開発ガイドラインをそれに合わせる。

### コミットメッセージの規約

**Conventional Commitsを推奨**:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type一覧**:
```
feat: 新機能 (minor version up)
fix: バグ修正 (patch version up)
docs: ドキュメント
style: フォーマット (コードの動作に影響なし)
refactor: リファクタリング
perf: パフォーマンス改善
test: テスト追加・修正
build: ビルドシステム
ci: CI/CD設定
chore: その他 (依存関係更新など)

BREAKING CHANGE: 破壊的変更 (major version up)
```

**良いコミットメッセージの例**:

```
feat(task): 重要度設定機能を追加

ユーザーがタスクに重要度(高/中/低)を設定できるようになりました。

実装内容:
- Taskモデルにimportanceフィールド追加
- CLI に --importance オプション追加
- 重要度によるソート機能実装

破壊的変更:
- Task型の構造が変更されました
- 既存のタスクデータはマイグレーションが必要です

Closes #123
BREAKING CHANGE: Task型にimportance必須フィールド追加
```

### プルリクエストのテンプレート

PRテンプレートは、リポジトリの `.github/pull_request_template.md` を使う。本文の構成はこのファイルが正であり、開発ガイドラインに写さない。プロジェクト固有の項目(例: 変更の種類、レビューポイント)はこのファイルに足してよいが、検証の証跡と人の確認が必要な項目の節は残す。

### スタックPRの扱い

スタックPR(ベースが別のフィーチャーブランチのPR)はマージ順事故の温床のため、原則として避ける:

- **可能な限り、ベースのマージを待って通常PR(base: main)にする**。複数の変更を並行させる場合は、PR間で変更ファイルを重複させず任意順でマージ可能にする
- やむを得ずスタックPRを使う場合は、**必ずベース側から順にマージする**。PR本文の依存注記だけでは機構的に防げない(実例: 先にスタック側をマージした結果、変更がベースブランチ止まりでmainに届かない事故が発生)
- **マージ後は「デフォルトブランチに期待する変化が実在するか」を検証する**(例: 変更したはずの設定値をmainで確認、Closesが発火してIssueが閉じたか確認)

## テスト戦略

### テストピラミッド

```
       /\
      /E2E\       少 (遅い、高コスト)
     /------\
    / 統合   \     中
   /----------\
  / ユニット   \   多 (速い、低コスト)
 /--------------\
```

**目標比率**:
- ユニットテスト: 70%
- 統合テスト: 20%
- E2Eテスト: 10%

### テストの書き方

**Given-When-Then パターン**:

```typescript
describe('TaskService', () => {
  describe('タスク作成', () => {
    it('正常なデータの場合、タスクを作成できる', async () => {
      // Given: 準備
      const service = new TaskService(mockRepository);
      const validData = { title: 'テスト' };

      // When: 実行
      const result = await service.create(validData);

      // Then: 検証
      expect(result.id).toBeDefined();
      expect(result.title).toBe('テスト');
    });

    it('タイトルが空の場合、ValidationErrorをスローする', async () => {
      // Given: 準備
      const service = new TaskService(mockRepository);
      const invalidData = { title: '' };

      // When/Then: 実行と検証
      await expect(
        service.create(invalidData)
      ).rejects.toThrow(ValidationError);
    });
  });
});
```

### カバレッジ目標

**測定可能な目標**:

```json
// jest.config.js
{
  "coverageThreshold": {
    "global": {
      "branches": 80,
      "functions": 80,
      "lines": 80,
      "statements": 80
    },
    "./src/services/": {
      "branches": 90,
      "functions": 90,
      "lines": 90,
      "statements": 90
    }
  }
}
```

**理由**:
- 重要なビジネスロジック(services/)は高いカバレッジを要求
- UI層は低めでも許容
- 100%を目指さない (コストと効果のバランス)

## コードレビュープロセス

### レビューの目的

1. **品質保証**: バグの早期発見
2. **知識共有**: チーム全体でコードベースを理解
3. **学習機会**: ベストプラクティスの共有

### 効果的なレビューのポイント

**レビュアー向け**:

1. **建設的なフィードバック**
```markdown
## ❌ 悪い例
このコードはダメです。

## ✅ 良い例
この実装だと O(n²) の時間計算量になります。
Map を使うと O(n) に改善できます:

```typescript
const taskMap = new Map(tasks.map(t => [t.id, t]));
const result = ids.map(id => taskMap.get(id));
```
```

2. **指摘の区分の明示**
```markdown
[必須] セキュリティ: パスワードがログに出力されています
[推奨] パフォーマンス: ループ内でのDB呼び出しを避けましょう
[提案] 可読性: この関数名をもっと明確にできませんか？
[質問] この処理の意図を教えてください
```

3. **ポジティブなフィードバックも**
```markdown
✨ この実装は分かりやすいですね！
👍 エッジケースがしっかり考慮されています
💡 このパターンは他でも使えそうです
```

**レビュイー向け**:

1. **セルフレビューを実施**
   - PR作成前に自分でコードを見直す
   - 説明が必要な箇所にコメントを追加

2. **小さなPRを心がける**
   - 1PR = 1機能
   - 変更ファイル数: 10ファイル以内を推奨
   - 変更行数: 300行以内を推奨

3. **説明を丁寧に**
   - なぜこの実装にしたか
   - 検討した代替案
   - 特に見てほしいポイント

### レビュー時間の目安

- 小規模PR (100行以下): 15分
- 中規模PR (100-300行): 30分
- 大規模PR (300行以上): 1時間以上

**原則**: 大規模PRは避け、分割する

## 自動化の推進（該当する場合）

### 品質チェックの自動化

**自動化項目とツールの例**(ツールは技術スタックに合わせて選ぶ。以下は TypeScript の場合の例である。Python の場合の例は、本ハーネスの道具である pytest・ruff・basedpyright):

1. **Lintチェック**
   - **ESLint 9.x** + **@typescript-eslint**
     - TypeScript専用ルールセットでコーディング規約を統一
     - 潜在的なバグや非推奨パターンを自動検出
     - 設定ファイル: `eslint.config.js` (Flat Config形式)

2. **コードフォーマット**
   - **Prettier 3.x**
     - コードスタイルを自動整形し、レビュー時の議論を削減
     - ESLintと併用し、`eslint-config-prettier`で競合を回避
     - 設定ファイル: `.prettierrc`

3. **型チェック**
   - **TypeScript Compiler (tsc) 5.x**
     - `tsc --noEmit`で型エラーのみをチェック
     - ビルドとは独立して型安全性を検証
     - 設定ファイル: `tsconfig.json`

4. **テスト実行**
   - **Vitest 2.x**
     - Viteベースで高速起動・実行
     - TypeScript/ESMをネイティブサポートし、設定不要で動作
     - カバレッジ測定（@vitest/coverage-v8）が標準搭載
     - モダンな開発体験とHMR対応

5. **ビルド確認**
   - **TypeScript Compiler (tsc)**
     - 標準コンパイラで型チェック付きビルドを保証
     - 追加ツール不要でシンプルな構成
     - `tsconfig.json`で出力設定を一元管理

**実装方法**:

**1. ローカル品質ゲート（必須の経路）**

上の検査を1つのコマンドにまとめ、PR作成前に必ず実行して全緑を確認する。ネットワークや外部サービスに依存させず、誰の環境でも同じ結果になるようにする。以下は npm の場合の例である。

```json
// package.json
{
  "scripts": {
    "quality-gate": "npm run lint && npm run typecheck && npm run test && npm run build"
  }
}
```

本プラットフォームでは `uv run python3 scripts/local_quality_gate.py` が該当する(テスト・lint・型検査・steering lint 等を固定順で実行する)。

**2. CI (GitHub Actions)（任意）**

CIは必須の経路にしない。利用権限と予算を確認した利用者が、手動実行の補助として使う。push・pull_request では自動起動せず、**CIの成功をPRの完了条件にしない**(外部自動化ポリシー `docs/external-automation-policy.md`)。

```yaml
# .github/workflows/ci.yml
name: CI
on:
  workflow_dispatch:
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '24'
      - run: npm ci
      - run: npm run lint
      - run: npm run typecheck
      - run: npm run test
      - run: npm run build
```

**3. Pre-commit フック（任意。以下は Husky 9.x + lint-staged の例）**
```json
// package.json
{
  "scripts": {
    "prepare": "husky",
    "lint": "eslint .",
    "format": "prettier --write .",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "build": "tsc"
  },
  "lint-staged": {
    "*.{ts,tsx}": [
      "eslint --fix",
      "prettier --write"
    ]
  }
}
```
```bash
# .husky/pre-commit
npx lint-staged
npm run typecheck
```

**導入効果**:
- コミット前に自動チェックが走り、不具合コードの混入を防止
- PR作成前にローカル品質ゲートを全緑にすることで、マージ前の品質を外部サービスに依存せず担保
- 早期発見により、修正コストを最大80%削減（バグ検出が本番後の場合と比較）

**この構成例を選んだ理由**(TypeScript の場合):
- 2025年時点でのTypeScriptエコシステムにおける標準的かつモダンな構成
- ツール間の互換性が高く、設定の衝突が少ない
- 開発体験と実行速度のバランスが優れている

## チェックリスト

- [ ] ブランチ戦略が AGENTS.md と一致している(作業ブランチ + PR → main)
- [ ] コミットメッセージ規約が明確である
- [ ] PRテンプレートが用意されている
- [ ] テストの種類とカバレッジ目標が設定されている
- [ ] コードレビュープロセスが定義されている
- [ ] ローカル品質ゲート(単一コマンド)が定義されている(CIは任意で、成功を完了条件にしない)

## レビュー・検証の運用知見

### 基盤ツールの「概念語彙」を監査する

ハーネス中立の文書を書くとき、ツール名だけでなく**そのツールの機能の呼称**も監査対象にする。著者には自分の語彙の染み込みが見えないため、著者と別の実行主体によるレビューが有効である。
