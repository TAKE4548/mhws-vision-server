# Backend Technical Architecture

本リポジトリ（バックエンドサーバー）の内部構造と実装詳細について定義します。

---

## 1. アプリケーション構造
バックエンドは FastAPI を使用し、以下のレイヤー構造に従って実装されています。

### レイヤー定義
1. **Routing層 (`src/api/`)**
    - HTTPリダイレクト、バリデーション、Pydanticを用いたスキーマ変換を担当。
2. **Service層 (`src/services/`)**
    - ビジネスロジックの核。タスクキュー管理、ビジョンエンジンへのアダプター呼び出し、DB操作の調整を担当。
3. **Domain/Vision層 (`src/vision/`)**
    - 画像処理、OCR、パターンマッチングの実行コア。
4. **Infrastructure層 (`src/db/`, `src/core/`)**
    - コンフィグ管理、DB接続（SQLAlchemy）、共通ユーティリティ。

## 2. 解析パイプライン (Vision Pipeline)
動画解析は非同期に実行され、以下のステップを通過します。

1. **Ingestion**: `POST /api/v1/analyze/video` によるアップロード。
2. **Setup**: ROI（関心領域）の設定。
3. **Preprocessing**: 動画フレームの抽出とクロップ。
4. **Inference**: レア度、スロット、スキルの抽出（OCR/マッチング）。
5. **Consolidation**: `MasterMatcher` によるデータの正規化と補正。
6. **Persistence**: SQLiteへの保存とステータス更新。

### 3. 非同期タスク管理
解析処理は FastAPI の `BackgroundTasks` を利用してインプロセスで実行されます。

- **解析フロー**:
  1. **ジョブ登録**: `POST /analyze/video` で動画をアップロードし、DBに `PENDING` 状態のレコードを作成。
  2. **解析開始**: `POST /analyze/start/{job_id}` でプロファイルIDを指定し、バックグラウンドタスクを起動。
  3. **進捗通知 (SSE)**: `GET /analyze/events/{job_id}` を通じて、進捗や抽出結果をリアルタイム通知。
- **タスク管理**: `src/services/task_queue.py` がジョブの状態遷移（pending -> processing -> completed/failed/cancelled）を管理。
- **イベント管理**: `src/services/events.py` の `JobEventManager` がメモリ内で SSE 用のキューイングと配信を仲介。

## 4. エラーハンドリング指針
- ビジョンエンジン等の外部依存部分でのエラーは、Jobのステータスを `failed` に更新し、エラーメッセージをユーザーが（ステータス確認API経由で）確認できるようにします。
- メインのAPIスレッドをブロックする例外は発生させないように設計されています。

---

## 5. 関連ドキュメント
- [Vision Pipeline 詳細](./features/VISION_PIPELINE.md)
- [Task Queue 詳細](./features/TASK_QUEUE.md)
- [DB Schema](./DATABASE.md)
