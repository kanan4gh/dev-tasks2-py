# 開発ガイドライン (Development Guidelines)

<!-- 技術スタックについて: このテンプレートのコード例・ファイル名は TypeScript を例にしている。既定の技術スタックではないため、プロジェクトの技術スタック(docs/architecture.md)に合わせて書き換える -->

## コーディング規約

### 命名規則

#### 変数・関数

**例: TypeScript/JavaScript**:
```typescript
// ✅ 良い例
const userProfileData = fetchUserProfile();
function calculateTotalPrice(items: CartItem[]): number { }

// ❌ 悪い例
const data = fetch();
function calc(arr: any[]): number { }
```

**原則**:
- 変数: camelCase、名詞または名詞句
- 関数: camelCase、動詞で始める
- 定数: UPPER_SNAKE_CASE
- Boolean: `is`, `has`, `should`で始める

#### クラス・インターフェース

```typescript
// クラス: PascalCase、名詞
class TaskManager { }
class UserAuthenticationService { }

// インターフェース: PascalCase、I接頭辞またはなし
interface ITaskRepository { }
interface Task { }

// 型エイリアス: PascalCase
type TaskStatus = 'todo' | 'in_progress' | 'completed';
```

### コードフォーマット

**インデント**: [2スペース/4スペース/タブ]

**行の長さ**: 最大[80/100/120]文字

**例**:
```typescript
// [言語] コードフォーマット例
[コード例]
```

### コメント規約

**関数・クラスのドキュメント**:
```typescript
/**
 * タスクの合計数を計算する
 *
 * @param tasks - 計算対象のタスク配列
 * @param filter - フィルター条件(オプション)
 * @returns タスクの合計数
 * @throws {ValidationError} タスク配列が不正な場合
 */
function countTasks(
  tasks: Task[],
  filter?: TaskFilter
): number {
  // 実装
}
```

**インラインコメント**:
```typescript
// ✅ 良い例: なぜそうするかを説明
// キャッシュを無効化して、最新データを取得
cache.clear();

// ❌ 悪い例: 何をしているか(コードを見れば分かる)
// キャッシュをクリアする
cache.clear();
```

### エラーハンドリング

**原則**:
- 予期されるエラー: 適切なエラークラスを定義
- 予期しないエラー: 上位に伝播
- エラーを無視しない

**例**:
```typescript
// エラークラス定義
class ValidationError extends Error {
  constructor(
    message: string,
    public field: string,
    public value: unknown
  ) {
    super(message);
    this.name = 'ValidationError';
  }
}

// エラーハンドリング
try {
  const task = await taskService.create(data);
} catch (error) {
  if (error instanceof ValidationError) {
    console.error(`検証エラー [${error.field}]: ${error.message}`);
    // ユーザーにフィードバック
  } else {
    console.error('予期しないエラー:', error);
    throw error; // 上位に伝播
  }
}
```

## Git運用ルール

### ブランチ戦略

ブランチ・PR・品質確認の運用は `AGENTS.md` に従う(本書と食い違う場合は `AGENTS.md` を優先する)。

**ブランチ種別**:
- `main`: リリース可能な状態。直接コミットしない
- `feature/[機能名]`: 新機能開発
- `fix/[修正内容]`: バグ修正
- `refactor/[対象]`: リファクタリング

**フロー**: 最新の `main` から作業ブランチを作成し、作業完了後にPRで `main` へマージする
```
main
  ├─ feature/task-management
  ├─ feature/user-auth
  └─ fix/task-validation
```

### コミットメッセージ規約

**フォーマット**:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**:
- `feat`: 新機能
- `fix`: バグ修正
- `docs`: ドキュメント
- `style`: コードフォーマット
- `refactor`: リファクタリング
- `test`: テスト追加・修正
- `chore`: ビルド、補助ツール等

**例**:
```
feat(task): タスクの重要度設定機能を追加

ユーザーがタスクに重要度(高/中/低)を設定できるようにしました。
- Taskモデルにimportanceフィールドを追加
- CLIに--importanceオプションを追加
- 重要度によるソート機能を実装

Closes #123
```

### プルリクエストプロセス

**作成前のチェック**:
- [ ] ローカル品質ゲート `[品質ゲートのコマンド]` が全緑(テスト・Lint・型チェックを含む)
- [ ] 競合が解決されている

**PRテンプレート**: `.github/pull_request_template.md` を使う(本文の構成はこのファイルが正)。プロジェクト固有の項目はこのファイルに足してよいが、検証の証跡と人の確認が必要な項目の節は残す

**レビュープロセス**:
1. セルフレビュー
2. ローカル品質ゲートの実行(全緑。CIは任意で、成功をマージ条件にしない)
3. レビュアーアサイン
4. レビューフィードバック対応
5. 承認後マージ

## テスト戦略

### テストの種類

#### ユニットテスト

**対象**: 個別の関数・クラス

**カバレッジ目標**: [80/90/100]%

**例**:
```typescript
describe('TaskService', () => {
  describe('create', () => {
    it('正常なデータでタスクを作成できる', async () => {
      const service = new TaskService(mockRepository);
      const task = await service.create({
        title: 'テストタスク',
        description: '説明',
      });

      expect(task.id).toBeDefined();
      expect(task.title).toBe('テストタスク');
    });

    it('タイトルが空の場合ValidationErrorをスローする', async () => {
      const service = new TaskService(mockRepository);

      await expect(
        service.create({ title: '' })
      ).rejects.toThrow(ValidationError);
    });
  });
});
```

#### 統合テスト

**対象**: 複数コンポーネントの連携

**例**:
```typescript
describe('Task CRUD', () => {
  it('タスクの作成・取得・更新・削除ができる', async () => {
    // 作成
    const created = await taskService.create({ title: 'テスト' });

    // 取得
    const found = await taskService.findById(created.id);
    expect(found?.title).toBe('テスト');

    // 更新
    await taskService.update(created.id, { title: '更新後' });
    const updated = await taskService.findById(created.id);
    expect(updated?.title).toBe('更新後');

    // 削除
    await taskService.delete(created.id);
    const deleted = await taskService.findById(created.id);
    expect(deleted).toBeNull();
  });
});
```

#### E2Eテスト

**対象**: ユーザーシナリオ全体

**例**:
```typescript
describe('タスク管理フロー', () => {
  it('ユーザーがタスクを追加して完了できる', async () => {
    // タスク追加
    await cli.run(['add', '新しいタスク']);
    expect(output).toContain('タスクを追加しました');

    // タスク一覧表示
    await cli.run(['list']);
    expect(output).toContain('新しいタスク');

    // タスク完了
    await cli.run(['complete', '1']);
    expect(output).toContain('タスクを完了しました');
  });
});
```

### テスト命名規則

**パターン**: `[対象]_[条件]_[期待結果]`

**例**:
```typescript
// ✅ 良い例
it('create_emptyTitle_throwsValidationError', () => { });
it('findById_existingId_returnsTask', () => { });
it('delete_nonExistentId_throwsNotFoundError', () => { });

// ❌ 悪い例
it('test1', () => { });
it('works', () => { });
it('should work correctly', () => { });
```

### モック・スタブの使用

**原則**:
- 外部依存(API、DB、ファイルシステム)はモック化
- ビジネスロジックは実装を使用

**例**:
```typescript
// リポジトリをモック化
const mockRepository: ITaskRepository = {
  save: jest.fn(),
  findById: jest.fn(),
  findAll: jest.fn(),
  delete: jest.fn(),
};

// サービスは実際の実装を使用
const service = new TaskService(mockRepository);
```

## コードレビュー基準

### レビューポイント

**機能性**:
- [ ] 要件を満たしているか
- [ ] エッジケースが考慮されているか
- [ ] エラーハンドリングが適切か

**可読性**:
- [ ] 命名が明確か
- [ ] コメントが適切か
- [ ] 複雑なロジックが説明されているか

**保守性**:
- [ ] 重複コードがないか
- [ ] 責務が明確に分離されているか
- [ ] 変更の影響範囲が限定的か

**パフォーマンス**:
- [ ] 不要な計算がないか
- [ ] メモリリークの可能性がないか
- [ ] データベースクエリが最適化されているか

**セキュリティ**:
- [ ] 入力検証が適切か
- [ ] 機密情報がハードコードされていないか
- [ ] 権限チェックが実装されているか

### レビューコメントの書き方

**建設的なフィードバック**:
```markdown
## ✅ 良い例
この実装だと、タスク数が増えた時にパフォーマンスが劣化する可能性があります。
代わりに、インデックスを使った検索を検討してはどうでしょうか？

## ❌ 悪い例
この書き方は良くないです。
```

**指摘の区分の明示**:
- `[必須]`: 修正必須
- `[推奨]`: 修正推奨
- `[提案]`: 検討してほしい
- `[質問]`: 理解のための質問

## 開発環境セットアップ

### 必要なツール

| ツール | バージョン | インストール方法 |
|--------|-----------|-----------------|
| [ツール1] | [バージョン] | [コマンド] |
| [ツール2] | [バージョン] | [コマンド] |

### セットアップ手順

```bash
# 1. リポジトリのクローン
git clone [URL]
cd [project-name]

# 2. 依存関係のインストール
[インストールコマンド]

# 3. 環境変数の設定
cp .env.example .env
# .envファイルを編集

# 4. 開発サーバーの起動
[起動コマンド]
```

### プロダクトの確認コマンド

<!-- ローカル品質ゲートに含まれないプロダクトの検査(例: npm test)を書く。add-feature の段1が実行する。なければ「なし」と書く -->

```bash
[確認コマンド]
```

### 推奨開発ツール(該当する場合)

- [ツール1]: [説明]
- [ツール2]: [説明]