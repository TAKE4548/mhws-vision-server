# System Sequence: 非同期解析フロー (API)

本ドキュメントでは、解析実行（キュー投入）から完了までのバックグラウンド処理に伴う API 通信と状態遷移を定義します。

---

## API シーケンス
アップロード完了後の `pending` 状態から、明示的な `start_analysis` リクエストによって解析が開始されるフローを確認します。

```mermaid
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (API)
    participant TQ as TaskManager (Async)
    participant DB as SQLite

    Note over FE,BE: 1. 解析開始の指示
    FE->>BE: POST /api/v1/analyze/start/{job_id}
    Note right of FE: Body: { profile_id: "uuid-..." }
    BE->>DB: Jobのステータスを pending -> processing に更新
    BE->>TQ: プロファイル情報を添えて解析タスクをキューイング
    BE-->>FE: HTTP 200 OK (Analysis Started)

    Note over FE,BE: 2. 解析ステータス監視
    loop ポーリング (例: 3秒間隔)
        FE->>BE: GET /api/v1/analyze/status/{job_id}
        BE->>DB: Jobレコード取得
        DB-->>BE: job.status, job.progress
        BE-->>FE: HTTP 200 OK
        Note left of BE: Response: { data: { status: "processing", progress: 0.45 } }
    end

    Note over BE,TQ: 3. バックグラウンド処理 (BE内部)
    loop 各解析バッチ
        TQ->>TQ: Vision Engine (指定されたROIプロファイルを使用)
        TQ->>DB: progress をインクリメント
    end
    TQ->>DB: ステータスを completed に更新

    Note over FE,BE: 4. 完了検知
    FE->>BE: GET /api/v1/analyze/status/{job_id}
    BE-->>FE: Response: { data: { status: "completed", progress: 1.0 } }
```

## OpenAPI 仕様との整合性チェック
- [x] `POST /analyze/start/{job_id}`: ROIプロファイルを指定して解析を開始する仕様を追加。
- [x] `GET /analyze/status/{job_id}`: `pending` 状態から `processing` へ遷移する管理フローと一致。

---

## 実装上の注意
- **プロファイルのバリデーション**: `start` リクエスト時に指定された `profile_id` が存在するか、または `custom_roi` が現在の動画解像度と適合するかをチェックする必要があります。
- **排他制御**: 同じ `job_id` に対して二重に `start` が呼ばれた場合、409 Conflict または 200 OK (既に実行中) を返す設計が必要です。
