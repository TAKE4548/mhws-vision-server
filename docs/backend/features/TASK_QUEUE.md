# Task Queue & Async Workflow Spec

本ドキュメントは、バックグラウンドでの動画解析タスクの実行管理およびその非同期フローについて定義します。

---

## 1. 非同期処理のアーキテクチャ
解析処理は重いため、HTTPリクエスト内で完結させず、非同期タスクとして実行します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Frontend
    participant API as FastAPI (Main)
    participant TQ as TaskManager
    participant DB as SQLite
    participant VS as VisionService

    FE->>API: POST /analyze/video
    API->>DB: Jobレコード作成 (status: pending)
    API->>TQ: 背景タスク登録
    API-->>FE: Job ID を返却 (202 Accepted)

    Note over TQ,VS: 非同期処理実行
    TQ->>DB: ステータス更新 (status: processing)
    loop 各フレーム解析
        TQ->>VS: フレーム解析実行
        TQ->>DB: 進捗更新 (progress: N.N)
    end
    TQ->>DB: 結果保存 & ステータス更新 (status: completed)
```

## 2. 実装クラス: `TaskManager`
`src/services/task_queue.py` に実装された `TaskManager` は以下の責任を持ちます。

1. **ジョブのライフサイクル管理**: DB上の `JobModel` の状態遷移を責務とします。
2. **進捗追跡**: 解析パイプラインから報告される進捗を DB へ同期します。
3. **エラーキャプチャ**: 実行中の例外をキャッチし、DBにエラーメッセージを記録した上でジョブを `failed` 状態にします。

## 3. 並列実行とスケーラビリティ
- 現状の実装はシングルの Python プロセス内での `BackgroundTasks` に限定されています。
- 将来的なスケーリング（複数サーバー構成）が必要な場合は、Redis 等のブローカーを用いた Celery または RQ への移行を検討します。

---

## 4. [Forbidden] 事項
- **Blocking Input**: メインスレッドでファイルI/Oの完了を待機しないこと（`aiofiles` 等を用いた非同期I/Oの徹底）。
- **Silent Failures**: バックグラウンドタスク内で発生したエラーをログ出力せず、またはDBに記録せずに終了させること。
