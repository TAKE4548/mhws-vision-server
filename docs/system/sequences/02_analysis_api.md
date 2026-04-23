# System Sequence: 非同期解析フロー (API)

本ドキュメントでは、解析実行（キュー投入）から完了までのバックグラウンド処理に伴うリアルタイムなイベント通知（SSE）と、キャンセルやリカバリを含む状態遷移を定義します。

---

## API シーケンス
アップロード完了後の `pending` 状態から、明示的な `start_analysis` リクエストによって解析が開始されるフローを確認します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (API)
    participant TQ as TaskManager (Async)
    participant DB as SQLite

    Note over FE,BE: 1. 動画のアップロード
    FE->>BE: POST /api/v1/analyze/video
    Note right of FE: Body: multipart/form-data (video)
    BE->>DB: Jobレコード(pending状態)を新規作成
    BE-->>FE: HTTP 202 Accepted (job_id返却)

    Note over FE,BE: 2. 解析開始の指示
    FE->>BE: POST /api/v1/analyze/start/{job_id}
    Note right of FE: Body: { profile_id: "uuid-..." }
    BE->>DB: Jobのステータスを processing または queued に更新
    BE->>TQ: プロファイル情報を添えて解析タスクをキューイング
    BE-->>FE: HTTP 200 OK (Analysis Started)

    Note over FE,BE: 3. SSE イベントストリームの確立
    FE->>BE: GET /api/v1/analyze/events/{job_id}
    BE-->>FE: Connection Established (text/event-stream)

    Note over BE,TQ: 3. バックグラウンド処理 (BE内部)
    loop 各バッチ処理
        TQ->>DB: Jobのキャンセル状態(status)を確認
        break status == cancelled
            TQ->>TQ: 処理ループを安全に中断・破棄
            BE-->>FE: [Event: job_cancelled]
        end

        TQ->>TQ: Vision Engine: フレーム抽出
        TQ->>TQ: Static Assets: キャプチャ画像をWebPとして保存
        TQ->>DB: capture_id をステータス processing で保存
        BE-->>FE: [Event: capture_extracted] (capture_id: 123)

        TQ->>TQ: Vision Engine: OCR & 解析
        TQ->>DB: 解析結果 (image_urlを含む) を保存し、ステータスを更新
        TQ->>DB: progress をインクリメント
        
        alt 解析成功
            BE-->>FE: [Event: talisman_analyzed] (capture_id: 123, 取得データ)
        else 特殊なフレームで解析不能
            BE-->>FE: [Event: analysis_error] (capture_id: 124, message)
        end
        BE-->>FE: [Event: progress] (progress: 0.15)
    end
    
    TQ->>DB: ステータスを completed に更新
    BE-->>FE: [Event: job_completed]

    Note over FE,BE: 4. キャンセル指示 (途中の場合)
    FE->>BE: POST /api/v1/analyze/cancel/{job_id}
    BE->>DB: Jobステータスを cancelled に更新
    Note right of BE: 実行中のタスクは次のバッチの切れ目で停止。それまでに保存された護石データは保持される。
    BE-->>FE: HTTP 200 OK
```

## 異常系・リカバリ仕様

### 通信切断時のレジューム（リカバリ）
バックグラウンド移行後などに SSE が切断された場合、再接続時に以下の手順で状態を復元します。
1. **RESTによる現状復元**: FEから `GET /api/v1/talismans?job_id={job_id}` と `GET /api/v1/analyze/status/{job_id}` を叩き、既存の抽出済みリストと進捗を取得。
2. **SSE再接続**: 次に `GET /api/v1/analyze/events/{job_id}` へ再接続。
3. **重複マージ (FE側の責任)**: RESTの取得結果と再接続直後に届くSSEイベント内で同じ `capture_id` が存在した場合、FE側のストア内で適切にマージ・上書き処理を行うこと。

### サーバークラッシュ（ゾンビジョブ対策）
非同期プロセスがクラッシュし、ジョブが `processing` 状態のままスタックするケースの対策。
- 最後に `progress` が更新された時間（DBの `updated_at` など）から、一定時間（例: 10分）経過した段階で、アクセス時に自動的に `failed` 扱い（タイムアウト）とするロジックを実装します。

### 致命的なエラー (ファイル破損等)
途中の一部の画像抽出失敗（`analysis_error`）とは異なり、動画コーデックが対応外である等の致命的エラーが発生した場合は、TQが直ちにジョブを停止し、`[Event: job_failed]` を発行してストリームを切断します。

---

## OpenAPI 仕様との整合性チェック
- [x] `POST /analyze/cancel/{job_id}`: ジョブキャンセル機能の追加。
- [x] `GET /analyze/events/{job_id}`: SSE エンドポイントの追加および Event ペイロード定義。
