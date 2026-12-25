# 機能設計書作成ガイド

> **技術スタックについて**: 本ガイドのコード例・ファイル名・ツール名は、TypeScript(Node.js)のプロジェクトを例にしている。既定の技術スタックではない。プロジェクトの技術スタック(`docs/architecture.md`)に合わせて読み替える。

このガイドは、プロダクト要求定義書(PRD)に基づいて機能設計書を作成するための実践的な指針を提供します。

## 機能設計書の目的

機能設計書は、PRDで定義された「何を作るか」を「どう実現するか」に落とし込むドキュメントです。

**主な内容**:
- システム構成図
- データモデル
- コンポーネント設計
- アルゴリズム設計（該当する場合）
- UI設計
- エラーハンドリング

## 作成の基本フロー

### ステップ1: PRDの確認

機能設計書を作成する前に、必ずPRDを確認します。

```
Claude CodeにPRDから機能設計書を作成してもらう際のプロンプト例:

PRDの内容に基づいて機能設計書を作成してください。
特に優先度P0(MVP)の機能に焦点を当ててください。
```

### ステップ2: システム構成図の作成

#### Mermaid記法の使用

システム構成図はMermaid記法で記述します。

**基本的な3層アーキテクチャの例**:
```mermaid
graph TB
    User[ユーザー]
    CLI[CLIレイヤー]
    Service[サービスレイヤー]
    Data[データレイヤー]

    User --> CLI
    CLI --> Service
    Service --> Data
```

**より詳細な例**:
```mermaid
graph TB
    User[ユーザー]
    CLI[CLIインターフェース]
    Commander[Commander.js]
    TaskManager[TaskManager]
    ImportanceEstimator[ImportanceEstimator]
    FileStorage[FileStorage]
    JSON[(tasks.json)]

    User --> CLI
    CLI --> Commander
    Commander --> TaskManager
    TaskManager --> ImportanceEstimator
    TaskManager --> FileStorage
    FileStorage --> JSON
```

### ステップ3: データモデル定義

#### 型定義で明確に

データモデルはプロジェクトの言語の型定義(例: TypeScript の interface、Python の dataclass)で定義します。以下は TypeScript の例です。

**基本的なTask型の例**:
```typescript
interface Task {
  id: string;                    // UUID v4
  title: string;                 // 1-200文字
  description?: string;          // オプション、Markdown形式
  status: TaskStatus;            // 'todo' | 'in_progress' | 'completed'
  importance: TaskImportance;    // 'high' | 'medium' | 'low'
  estimatedImportance?: TaskImportance;  // 自動推定された重要度
  dueDate?: Date;                // 期限
  createdAt: Date;               // 作成日時
  updatedAt: Date;               // 更新日時
  statusHistory?: StatusChange[]; // ステータス変更履歴
}

type TaskStatus = 'todo' | 'in_progress' | 'completed';
type TaskImportance = 'high' | 'medium' | 'low';

interface StatusChange {
  from: TaskStatus;
  to: TaskStatus;
  changedAt: Date;
}
```

**重要なポイント**:
- 各フィールドにコメントで説明を追加
- 制約（文字数、形式など）を明記
- オプションフィールドには`?`を付ける
- 型エイリアスで可読性を向上

#### ER図の作成

複数のエンティティがある場合、ER図で関連を示します。

```mermaid
erDiagram
    TASK ||--o{ SUBTASK : has
    TASK ||--o{ TAG : has
    USER ||--o{ TASK : creates

    TASK {
        string id PK
        string title
        string status
        datetime createdAt
    }
    SUBTASK {
        string id PK
        string taskId FK
        string title
    }
```

### ステップ4: コンポーネント設計

各レイヤーの責務を明確にします。

#### CLIレイヤー

**責務**: ユーザー入力の受付、バリデーション、結果の表示

```typescript
// CommandLineInterface
class CLI {
  // ユーザー入力を受け付ける
  parseArguments(): Command;

  // 結果を表示する
  displayResult(result: Result): void;

  // エラーを表示する
  displayError(error: Error): void;
}
```

#### サービスレイヤー

**責務**: ビジネスロジックの実装

```typescript
// TaskManager
class TaskManager {
  // タスクを作成する
  createTask(data: CreateTaskData): Task;

  // タスク一覧を取得する
  listTasks(filter?: FilterOptions): Task[];

  // タスクを更新する
  updateTask(id: string, data: UpdateTaskData): Task;

  // タスクを削除する
  deleteTask(id: string): void;
}
```

#### データレイヤー

**責務**: データの永続化と取得

```typescript
// FileStorage
class FileStorage {
  // データを保存する
  save(data: any): void;

  // データを読み込む
  load(): any;

  // ファイルが存在するか確認する
  exists(): boolean;
}
```

### ステップ5: アルゴリズム設計（該当する場合）

複雑なロジック（例: 重要度自動推定）は詳細に設計します。

#### 重要度自動推定アルゴリズムの例

タスクの重要度は `high` / `medium` / `low`、機能の優先度は PRD の `P0` / `P1` / `P2` で表します。用語の区別は [用語集作成ガイド「2. 具体例を含める」](../glossary-creation/guide.md#2-具体例を含める) を参照します。以下の配点と閾値はアルゴリズムの説明用です。用語集の「期限24時間以内なら `high`」は別の判断基準の例です。

**入力**は評価時刻、タスクの期限（省略可）、作成日時、状態（`todo` / `in_progress` / `completed`）。**出力**はタスクの重要度です。

時刻差は24時間単位に換算し、`floor` で小さい方の整数へ丸めます。期限を1時間過ぎた場合、残日数は −1 なので期限超過です。

| 項目 | 区間と点数 | 重み |
|---|---|---:|
| 期限 | 超過（残日数 < 0）は100。0〜3日は90、4〜7日は70、8〜14日は50、15日以上は30、期限なしは20 | 50% |
| 経過時間 | 作成から7日未満は20、7〜13日は40、14〜20日は60、21〜29日は80、30日以上は100 | 20% |
| 状態 | `todo` は50、`in_progress` は100、`completed` は0 | 30% |

| 総合点 | 出力 |
|---|---|
| 70点以上 | `high` |
| 40点以上70点未満 | `medium` |
| 40点未満 | `low` |

```text
重要度を推定する(評価時刻, 期限, 作成日時, 状態):
    if 期限あり:
        残日数 = floor((期限 - 評価時刻) / 24時間)
        期限点 = 期限の表を残日数で引く
    else:
        期限点 = 20
    経過日数 = floor((評価時刻 - 作成日時) / 24時間)
    経過点 = 経過時間の表を経過日数で引く
    状態点 = 状態の表を状態で引く
    総合点 = 期限点 × 0.5 + 経過点 × 0.2 + 状態点 × 0.3
    return 総合点の表から重要度を返す
```

たとえば、期限まで24時間以内で期限を過ぎていない、作成直後の `todo` は `90 × 0.5 + 20 × 0.2 + 50 × 0.3 = 64` 点で `medium` です。境界のテストでは期限まで14日と15日、作成から29日と30日、総合点40点と70点の前後を確認します。

### ステップ6: ユースケース図

主要なユースケースをシーケンス図で表現します。

**タスク追加のフロー**:
```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant TaskManager
    participant ImportanceEstimator
    participant FileStorage

    User->>CLI: devtask add "タスク"
    CLI->>CLI: 入力をバリデーション
    CLI->>TaskManager: createTask(data)
    TaskManager->>TaskManager: タスクオブジェクト作成
    TaskManager->>ImportanceEstimator: estimate(task)
    ImportanceEstimator-->>TaskManager: 推定重要度
    TaskManager->>FileStorage: save(task)
    FileStorage-->>TaskManager: 成功
    TaskManager-->>CLI: 作成されたタスク
    CLI-->>User: "タスクを作成しました (ID: xxx)"
```

### ステップ7: UI設計（該当する場合）

CLIツールの場合、テーブル表示やカラーコーディングを定義します。

#### テーブル表示

```
┌──────────┬──────────────────┬────────────┬──────────┬───────────────┐
│ ID       │ タイトル          │ ステータス   │ 重要度    │ 期限           │
├──────────┼──────────────────┼────────────┼──────────┼───────────────┤
│ 7a5c6ff0 │ 牛乳を買って帰る.   │ 未着手      │ 高       │ 2025-11-05    │
│          │                  │            │          │ (あと1日)      │
└──────────┴──────────────────┴────────────┴──────────┴───────────────┘
```

#### カラーコーディング

**ステータスの色分け**:
- 完了 (completed): 緑
- 進行中 (in_progress): 黄
- 未着手 (todo): 白

**重要度の色分け**:
- 高 (high): 赤
- 中 (medium): 黄
- 低 (low): 青

### ステップ8: ファイル構造（該当する場合）

データの保存形式を定義します。

**例: CLIツールのデータ保存**:
```
.devtask/
├── tasks.json      # タスクデータ
└── config.json     # 設定データ
```

**tasks.json の例**:
```json
{
  "tasks": [
    {
      "id": "7a5c6ff0-5f55-474e-baf7-ea13624d73a4",
      "title": "牛乳を買って帰る",
      "description": "",
      "status": "todo",
      "importance": "high",
      "estimatedImportance": "medium",
      "dueDate": "2025-11-05T00:00:00.000Z",
      "createdAt": "2025-11-04T10:00:00.000Z",
      "updatedAt": "2025-11-04T10:00:00.000Z"
    }
  ]
}
```

### ステップ9: エラーハンドリング

エラーの種類と処理方法を定義します。

| エラー種別 | 処理 | ユーザーへの表示 |
|-----------|------|-----------------|
| 入力検証エラー | 処理を中断、エラーメッセージ表示 | "タイトルは1-200文字で入力してください" |
| ファイル読み込みエラー | 空の初期データで継続 | "データファイルが見つかりません。新規作成します" |
| タスクが見つからない | 処理を中断、エラーメッセージ表示 | "タスクが見つかりません (ID: xxx)" |

## 機能設計書のレビュー

### レビュー観点

Claude Codeにレビューを依頼します:

```
この機能設計書を評価してください。以下の観点で確認してください:

1. PRDの要件を満たしているか
2. データモデルは具体的か
3. コンポーネントの責務は明確か
4. アルゴリズムは実装可能なレベルまで詳細化されているか
5. エラーハンドリングは網羅されているか
```

### 改善の実施

Claude Codeの指摘に基づいて改善します。

## まとめ

機能設計書作成の成功のポイント:

1. **PRDとの整合性**: PRDで定義された要件を正確に反映
2. **Mermaid記法の活用**: 図表で視覚的に表現
3. **型定義**: データモデルをプロジェクトの言語の型で明確に
4. **詳細なアルゴリズム設計**: 複雑なロジックは具体的に
5. **レイヤー分離**: 各コンポーネントの責務を明確に
6. **実装可能なレベル**: 開発者が迷わず実装できる詳細度