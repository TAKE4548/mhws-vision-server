# Backend Architecture Specification

## [Role Requirement]
- **Role**: `role-engineer`, `role-architect`
- **Scope**: `src/`, `docs/system/`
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

## 3. データフローと解析パイプライン

### システムデータフロー
```mermaid
graph TD
    User([User]) -->|Video Upload| API[FastAPI API]
    API -->|Create Job| DB[(Database)]
    API -->|Accept| User
    
    User -->|ROI Preview Request| API
    API -->|Read Frame| CV_P[OpenCV Previewer]
    CV_P -->|ROI Crop| User
    
    subgraph "Background Processing"
        Worker[Task Worker] -->|Poll| DB
        Worker -->|Read Video| CV[OpenCV Processor]
        CV -->|ROI Crop| OCR[OCR / Slot Matcher]
        OCR -->|Correction| Master[Master Data Matcher]
        Master -->|Update Result| DB
    end
    
    User -->|Polling Status| API
    API -->|Read| DB
```

### 解析パイプラインのフェーズ
1.  **Ingestion**: `multipart/form-data` による動画の受け取りと保存。
2.  **Preprocessing**: OpenCVによる特定フレームのサンプリングと、ROI（関心領域）に基づいたクロップ処理。
3.  **Inference**:
    *   **Slot Detection**: 画像パターンマッチングによるスロット数・レベルの特定。
    *   **Skill/Rarity OCR**: テキスト認識によるスキル名・レベル・レア度の抽出。
4.  **Consolidation**: `MasterMatcher` による静的データとの照合と自動補正。
5.  **Persistence**: 信頼度スコアと共にDBへ保存し、ステータスを `Valid` または `Needs Selection` に更新。

---

## 4. ROIおよびマスターデータ処理方針

### ROI (Region of Interest) 設定
- **プレビュー機能**: ユーザーが設定した座標が正しいかを確認するため、`GET /api/v1/vision/preview` を通じてリアルタイムに切り抜き済みWebP画像を返却します。
- **初期フェーズ**: リポジトリ内の設定ファイル（`config.json` 等）または環境変数による固定値を使用。
- **拡張フェーズ**: 動画解像度や録画環境に応じた「ROIプロファイル」をDBで管理し、フロントエンドのGUI設定ツールと連携。

### マスターデータ管理
- **管理方針**: プロジェクト内に同梱された静的データセット（JSON形式等）をSingle Source of Truth (SSoT) とする。
- **照合ロジック**: スキル名誤読に対し、編集距離（Levenshtein distance）等を用いた類似度計算により、補正候補を自動的にサジェストまたは適用する。

---

## 5. [Forbidden] 事項 (Agent Architecture Guardrails)
- **[A-1]**: ビジョンエンジンのインスタンス化をエンドポイント関数内で行わないこと（DIまたはグローバル状態として管理）。
- **[A-2]**: 外部依存（Ollama等）の失敗時に 500 エラーをそのまま返さず、適切なバリデーションステータスに変換すること。
