# 実装ガイド (Implementation Guide)

> **技術スタックについて**: 本ガイドのコード例・ファイル名・ツール名は、TypeScript(Node.js)のプロジェクトを例にしている。既定の技術スタックではない。プロジェクトの技術スタック(`docs/architecture.md`)に合わせて読み替える。

## 言語別の規約(例: TypeScript/JavaScript)

プロジェクトの規約がある場合はそちらを優先します。採用技術は [技術仕様書](../../../../docs/architecture.md)、実装・テストの規約は [開発ガイドライン](../../../../docs/development-guidelines.md) を確認します。

### 型定義

公開する関数には引数と戻り値の型を示し、呼び出し側が使える値を明確にします。局所変数には、意図が明らかなら型推論を使います。外部データは受け取る時点で検証し、型が分かってから内部処理へ渡します。

- 配列や辞書は `string[]` や `Record<string, number>` などの組み込み型を使う。
- 拡張するオブジェクトの契約にはインターフェース、値の候補を表すユニオンには型エイリアスを使う。

```typescript
type TaskStatus = 'todo' | 'in_progress' | 'completed';

interface Task {
  id: string;
  title: string;
  status: TaskStatus;
}

function countOpenTasks(tasks: readonly Task[]): number {
  return tasks.filter(task => task.status !== 'completed').length;
}
```

### 命名規則

| 対象 | 規約と例 |
|---|---|
| 変数・関数 | camelCase。変数は `taskList`、関数は動作を表す `fetchTasks` |
| 真偽値 | `isCompleted`、`hasPermission`、`shouldRetry`、`canDelete` のように条件が読める名前 |
| クラス・型 | PascalCase。例は `TaskService`、`TaskRepository`、`TaskStatus` |
| 定数 | UPPER_SNAKE_CASE。例は `MAX_RETRY_COUNT` |
| ファイル | 同種の既存ファイルに合わせる。この例ではクラスは `TaskService.ts`、ユーティリティは `formatDate.ts`、コンポーネントは `TaskList.tsx` |

時間・容量など単位がある値は `timeoutMs` のように名前で単位を表します。ドメインの語は用語集と合わせます。

### 関数設計

計算、表示形式、外部への書き込みなど、変更理由の異なる責務を分けます。引数が多くなるときは、呼び出し側で項目名を示せるオプション型を検討します。

```typescript
interface TaskListOptions {
  status?: TaskStatus;
  limit?: number;
}

function selectTasks(tasks: readonly Task[], options: TaskListOptions): Task[] {
  const matching = options.status
    ? tasks.filter(task => task.status === options.status)
    : tasks;
  return matching.slice(0, options.limit ?? matching.length);
}

function taskLabel(task: Task): string {
  return task.status === 'completed' ? `[完了] ${task.title}` : task.title;
}
```

たとえば `selectTasks(tasks, { status: 'todo', limit: 10 })` は、表示文言を作る処理と切り分けて、選択順や件数だけを検証できます。

**関数の長さの目安**

- 目標は20行以内。
- 推奨は50行以内。
- 100行以上ではリファクタリングを検討する。

### エラーハンドリング

入力エラー、対象なし、外部処理の失敗を、呼び出し側が区別できる形で表します。エラーを変換するときは原因を保持し、利用者に示す文には対象と修正方法を含めます。

```typescript
class TaskReadError extends Error {}

async function loadTask(id: string): Promise<Task | null> {
  try {
    return await taskRepository.findById(id);
  } catch (cause) {
    throw new TaskReadError('タスクの取得に失敗しました', { cause });
  }
}
```

この例の `null` はリポジトリが返す「該当なし」です。呼び出し側は `TaskReadError` を取得に失敗した場合として扱えます。ユーザー向けの表示やログにエラーを変換する際は、内部情報や機密値を含めないよう確認します。

### 非同期処理

依存する処理は `await` で順序を表し、互いに独立した少数の処理は `Promise.all` でまとめられます。入力件数が増える処理では、サービス側の制限を確認し、同時実行数を制御します。

```typescript
const project = await projectRepository.findById(projectId);
const [tasks, members] = await Promise.all([
  taskRepository.findByProjectId(project.id),
  memberRepository.findByProjectId(project.id),
]);
```

片方の失敗で結果全体が使えない場合は、呼び出し側に失敗が伝わるようにします。結果を個別に使う場合は、それぞれの失敗時の扱いを決めます。

## コメント規約

### ドキュメントコメント

公開 API では、名前や型だけでは伝わらない制約、戻り値、失敗条件を示します。プロジェクトで使う書式に合わせ、入力の単位や副作用が呼び出し側に分かるようにします。

```typescript
/**
 * 期限が基準時刻より前のタスクを返す。
 * @param referenceTime - 判定に使う基準時刻
 * @returns 期限超過のタスク。該当なしなら空配列
 */
function overdueTasks(tasks: readonly ScheduledTask[], referenceTime: Date): ScheduledTask[] {
  return tasks.filter(task => task.dueDate && task.dueDate < referenceTime);
}
```

基準時刻を引数として受け取ると、呼び出し側は同じ時刻で複数の一覧を判定でき、テストでも期限ちょうどのケースを再現できます。

### インラインコメント

順序や条件が必要な理由、外部仕様の制約、変更時に守る前提を書きます。対応を追う TODO や FIXME には Issue を添えます。実装変更で古くなったコメントや不要なコメントアウトは整理します。

```typescript
// 保存に成功した後で一覧キャッシュを消し、次の参照で更新を反映する。
await repository.save(task);
taskListCache.clear();
```

引き継ぎに必要な一時対応は、次のように継続先を伝えます。

```typescript
// FIXME(#456): 一括読み込みに切り替えたら、一覧の取得回数を回帰テストで確認する。
```

## セキュリティ

### 入力検証

API、CLI、ファイルなどから受け取る値は、処理に使う前に型、必須項目、長さ、形式を検証します。許容範囲とエラー時の戻り方を決め、SQL に値を渡すときはパラメータ化したクエリを使います。

```typescript
function parseTaskTitle(input: unknown): string {
  if (typeof input !== 'string') throw new Error('タイトルを文字列で入力してください');

  const title = input.trim();
  const length = [...title].length; // Unicode コードポイント数
  if (length === 0 || length > 200) {
    throw new Error('タイトルは1〜200文字で入力してください（Unicode コードポイント）');
  }
  return title;
}
```

### 機密情報の管理

API キーなどの機密情報をコードにハードコードせず、実行環境の設定やプロジェクトで承認された保管先から受け取ります。未設定なら処理開始前に失敗させ、ログ・エラー・テストデータに実値を含めないようにします。

```typescript
const apiKey = process.env.API_KEY;
if (!apiKey) throw new Error('API_KEY が設定されていません');
```

## パフォーマンス

### データ構造の選択

同じ一覧を ID で繰り返し検索する処理では、最初に索引を作って再利用します。検索が1回だけの場合は構築コストも比較します。

```typescript
const tasksById = new Map(tasks.map(task => [task.id, task]));
const selectedTasks = selectedIds.map(id => tasksById.get(id));
```

### ループの最適化

各反復で同じ計算をしている場合は、その結果をループの外で求めます。要素だけを使う処理では `for...of` などで目的を明確にし、計算量や入出力が問題になっている場所を計測して確認します。

ファイルや API から大量に取り込む処理では、1件ずつ参照する経路とまとめて参照する経路で入出力の回数を比較します。まとめる場合も、結果と元の入力の対応を保ちます。

### メモ化

コストが高く、同じ入力で結果が繰り返し使われる処理に適用します。入力をどの値で識別するか、元データの更新時にいつキャッシュを破棄するかを決めます。

## テストコード

[AGENTS.md の「アプリのテストの置き場」](../../../../AGENTS.md#アプリのテストの置き場) に従います。追加した挙動には、通常の入力、境界の両側、利用者に返すエラーを確認するケースを選びます。

### テストの構造 (Given-When-Then)

準備、操作、検証を分けると、失敗がどの仕様を指すか読み取れます。入力検証の例では、最大長とその直後を対にして確認します。

```typescript
it('200文字のタイトルを受け付ける', () => {
  // Given
  const input = 'a'.repeat(200);

  // When
  const title = parseTaskTitle(input);

  // Then
  expect(title).toBe(input);
});

it('201文字のタイトルを拒否する', () => {
  const input = 'a'.repeat(201);

  expect(() => parseTaskTitle(input)).toThrow('タイトルは1〜200文字');
});
```

### モックの作成

保存や通信などの依存をインターフェース経由で差し替え、ケースごとに必要な応答を設定します。たとえばタスク取得なら、次の分岐を別々のケースで確認します。

| 依存の応答 | 確認する結果 |
|---|---|
| 対象のデータを返す | 取得結果が呼び出し側に渡る |
| 対象がなく `null` を返す | 対象なしとして扱われる |
| 接続エラーで失敗する | 接続エラーを原因とする取得エラーが伝わる |

共有モックの呼び出し履歴や応答設定は各テストで初期化します。

## リファクタリング

### マジックナンバーの排除

制約や単位のある値を定数にし、利用箇所で意味を読めるようにします。関連する境界テストも、変更すべき制約と固定して検証する挙動が分かるようにします。

```typescript
const MAX_RETRY_COUNT = 3;
const RETRY_DELAY_MS = 1_000;
```

### 関数の抽出

検証、計算、永続化を一つの関数で行っている場合は、それぞれの責務が読み取れる境界で切り出します。外部への書き込み順や例外の扱いを保てることを確認します。

```typescript
async function placeOrder(order: Order): Promise<void> {
  validateOrder(order);
  const total = calculateOrderTotal(order);
  await orderRepository.save({ ...order, total });
}
```

## チェックリスト

### 実装前

- [ ] プロジェクトの規約・用語と、近い実装の命名・型・責務を確認した
- [ ] 入力の境界、機密情報、失敗時の挙動、必要なテストを確認した

### 実装後

- [ ] 入力検証、SQL のパラメータ化、機密情報の取り扱いを確認した
- [ ] 型とエラー処理、不要な計算、前提を説明するコメントを確認した
- [ ] 正常系・境界・エラーのテストを実行した
- [ ] [AGENTS.md の「品質ゲートと実機受け入れ」](../../../../AGENTS.md#品質ゲートと実機受け入れ) に従って検証した

## LLM向け定義ファイルの記述規約

スキル(SKILL.md)・コマンド・エージェント定義はLLMが実行する「手順書」であり、曖昧さが実行者依存の挙動差を生む。

### 設計の具体形を転記する

設計書にツール呼び出しの具体形(Globパターン・コマンド・正規表現等)がある場合、定義ファイルには**その具体形をそのまま転記**する。散文で言い換えない。

```markdown
❌ 悪い例: 「YYYYMMDD- 接頭辞の作業ディレクトリを列挙する」(散文のみ)
✅ 良い例: 「`Glob('.steering/[0-9]*-*/tasklist.md')` で作業ディレクトリを列挙する
          (`YYYYMMDD-` 接頭辞のみが対象。`example/` 等の規約外ディレクトリは含めない)」
```

理由: 散文だけだと実行者(LLM)が広いパターンを選び、規約外のファイルを誤って処理する事故が起きる(実例あり)。具体形+意図の併記が最も堅牢。

### 既存ファイルの用語に引っ張られない

既存ファイルへ追記する際、そのファイル内の既存用語が設計書と食い違っている場合は**設計書の用語を優先**する(既存の食い違いに合わせて複製しない)。用語の正典はドキュメント(用語集・設計書)にある。

### ツール依存の手順にはフォールバックを併記する

特定ツール(worktree・プランモード・選択式承認UI等)を前提とする手順を書くときは、ツールが使えない環境向けのフォールバックを同時に書く。フォールバックは将来のハーネス中立化・移植時に**そのまま正文に昇格**でき、中立化コストが激減する(実例: ハーネス換装でadd-feature手順の中立版はフォールバックの昇格だけで成立した)。

### 手順書の抽出・移植では要約しない

展開形のテンプレート(観点ごとの行・問題ごとの記入欄)を「見やすく」1行に圧縮すると、実行上の意味(観点ごとに個別評価する等)が失われる。冗長に見える展開形こそが実行可能性を担保している。**整形したくなったら要約による情報欠落を疑う**(実例: レビュー観点表の圧縮を別モデルレビューが検出)。

### 参照への置き換えは委譲先の実在確認とセットで行う

記述を「◯◯を参照」に抽象化するときは、参照先が参照される情報を実際に持っているかを確認する(実例: 検証コマンドを技術スタック層への参照に置き換えたら、参照先にコマンドが列挙されていなかった)。

### 判定ロジックは中立コアに置き、アダプタがimportする

複数の実行環境(フック・lint・CI・複数ハーネス)で同じ判定が要る場合、実体は中立なCLI(例: `scripts/steering_lint.py`)に一元化し、各環境のフックはそれをimportするアダプタとする。逆方向(lintがフックをimport)はハーネスを外した瞬間に壊れる。importの解決はランタイムの環境変数ではなく**スクリプト自身の位置基準**が頑健(検査対象と設置場所が別になるテスト環境でも動く)。ハーネス差はプロトコル適合層(ルート解決・ループ防止)だけに閉じ込める。

## 実装・実挙動検証の運用（LLMエージェント向け）

実装ループと段2(実挙動検証)で繰り返し踏みやすい落とし穴と、その回避手法。

### worktree運用時はパスを毎回そのworktree基準で確定する

作業ツリー分離(worktree)で実装するとき、Edit/Write/Bash の対象パスは**常に現在のworktreeの絶対パス**を明示的に使う。記憶に残っている main リポジトリの絶対パスをそのまま使い回すと、worktree ではなく main 側のファイルを誤って編集する(実例: 実装ループ序盤で2回誤爆し `git checkout --` で復旧)。

- タスク開始時に対象パスを一度**変数化または明記**し、以降の Edit 呼び出しで使い回す
- Edit 系ツール呼び出しの前に、対象パスが現在のworktree配下かを確認する(不安なら `pwd` 相当で作業ディレクトリを再確認する)
- 誤編集に気づいたら、他の変更が無いことを確認のうえ `git checkout --` で即revertし、worktree側へ同じ変更を適用し直す

### Playwright MCP でネイティブダイアログのデフォルト値を検証するときはモックする

`window.prompt(message, defaultValue)` の第2引数は、実ブラウザでは入力欄への事前入力(デフォルト値)として機能する。しかし Playwright(CDP)の `browser_handle_dialog` は `accept: true` でも `promptText` 未指定だと**空文字を送信**し、実ブラウザの「デフォルト値のまま確定」を再現しない。そのため `dialog.accept()` 相当では「デフォルト値が表示されるか」を検証できない。

- デフォルト値の検証は、`window.prompt` を一時的にモックして**引数(第2引数)をキャプチャ**する方法を標準の代替手法とする
- 「デフォルト値のまま確定」の挙動を模す場合は、`browser_handle_dialog` の `promptText` に期待するデフォルト値を明示的に渡す
- 前提として、フロントエンド(JS)がユニットテスト対象外のプロジェクトでは、UI変更の実挙動確認はブラウザ操作(Playwright MCP等)に依存する。JS変更時は同様の手動/半自動検証が必要になる
