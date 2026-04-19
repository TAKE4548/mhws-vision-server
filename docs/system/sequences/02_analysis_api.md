# System Sequence: 非同期解析フロー (API)

本ドキュメントでは、解析実行から完了までのバックグラウンド処理に伴う API 通信と状態遷移を定義します。

---

## API シーケンス
本フローでは、非同期タスクの実行とポーリングによる進捗監視の整合性を確認します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (API)
    participant TQ as TaskManager (Async)
    participant DB as SQLite

    Note over FE,BE: 1. 解析ステータス監視
    loop ポーリング (例: 3秒間隔)
        FE->>BE: GET /api/v1/analyze/status/{job_id}
        BE->>DB: Jobレコード取得
        DB-->>BE: job.status, job.progress
        BE-->>FE: HTTP 200 OK
        Note left of BE: Response: { data: { status: "processing", progress: 0.45 } }
    end

    Note over BE,TQ: 2. バックグラウンド処理 (BE内部)
    TQ->>DB: ステータスを processing に更新
    loop 各解析バッチ
        TQ->>TQ: 実解析 (Vision Engine)
        TQ->>DB: progress をインクリメント
    end
    TQ->>DB: ステータスを completed に更新

    Note over FE,BE: 3. 完了検知
    FE->>BE: GET /api/v1/analyze/status/{job_id}
    BE-->>FE: Response: { data: { status: "completed", progress: 1.0 } }
```

## OpenAPI 仕様との整合性チェック
- [x] `GET /analyze/status/{job_id}`: `AnalysisJobResponse` 型を返し、`status` (enum) および `progress` (float) が含まれる仕様と一致。
- [ ] 懸念事項: 特になし。ポーリング間隔はフロントエンドの実装に依存するが、バックエンド側で頻繁なリクエストに対応できる設計（DBインデックス等）が必要。
