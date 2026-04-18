# Backend Architecture Specification

## [Role Requirement]
- **Role**: `role-engineer`
- **Scope**: `tmp/backend/src/`
- **Forbidden**: ビジネスロジックを `api/` (Routing層) に直接記述すること。

---

## 1. サーバー構成
- **Framework**: FastAPI
- **Process Manager**: Uvicorn
- **Background Worker**: Python BackgroundTasks (初期実装) または Celery/Redis (拡張時)

## 2. レイヤードアーキテクチャ
エージェントは以下のフォルダ規約に従ってコードを生成してください。

1. **Routing層 (`src/api/`)**
    - HTTPリダイレクト、バリデーションのみを担当。
    - Pydanticを使用したスキーマ変換。
2. **Service層 (`src/services/`)**
    - メインのビジネスロジック。
    - `src/vision` へのアダプターを用いた推論の呼び出し。
3. **Domain/Infrastructure層 (`src/core/`, `src/db/`)**
    - コンフィグ、DB接続、モデル定義。

---

## 3. 非同期処理の設計方針
動画解析などの重い処理は、以下のように制御します。
- **Request**: 解析開始をリクエスト。
- **Response**: `202 Accepted` と `job_id` を即座に返す。
- **Processing**: バックグラウンドで `InferenceEngine` を実行。結果は一時ストレージ（またはDB）に保存。
- **Polling**: フロントエンドが `job_id` を使って進捗を取得。

---

## 4. [Forbidden] 事項 (Agent Architecture Guardrails)
- **[A-1]**: ビジョンエンジンのインスタンス化をエンドポイント関数内で行わないこと（DIまたはグローバル状態として管理）。
- **[A-2]**: 外部依存（Ollama等）の失敗時に 500 エラーをそのまま返さず、適切なバリデーションステータスに変換すること。
