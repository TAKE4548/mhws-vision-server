# [MASTER GUIDE] Backend Development Main Flow

本ドキュメントは、バックエンド（FastAPI）の開発を担当するエージェント向けのマスターガイドです。以下のステップに従って開発を進めてください。

## [Role Requirement]
- **Role**: `role-engineer` (Backend Expert)
- **Scope**: `tmp/backend/src/`, `tmp/backend/docs/system/`
- **Forbidden**: Frontendのコード（`tmp/frontend/`）を直接編集すること。

---

## 開発ステップ

### Step 1: 型定義と通信規約の確立
- **参照**: `docs/system/API_CONTRACT.md`
- **作業**: Pydanticを用いたリクエスト・レスポンススキーマの定義。
- **目的**: フロントエンドとのインターフェースを固定し、平行開発を可能にする。

### Step 2: ビジョンロジックのアダプター実装
- **参照**: `docs/system/features/VISION_SERVICE.md`
- **作業**: 既存の `src/vision` を FastAPI のサービスとしてラップする。
- **制約**: 既存のビジョンロジックを破壊せず、DI（依存性注入）パターンで接続する。

### Step 3: 非同期タスクキューの構築
- **参照**: `docs/system/features/TASK_QUEUE.md`
- **作業**: 動画解析などの重い処理をバックグラウンドで実行する仕組みの実装。

### Step 4: APIエンドポイントの実装
- **参照**: `docs/system/ARCHITECTURE.md`
- **作業**: ルーティングの設定とビジネスロジックの結合。

---

## 完了定義 (Definition of Done)
- [ ] `pytest` による各エンドポイントの正常系テストがパスすること。
- [ ] APIスキーマが `API_CONTRACT.md` と100%一致すること。
- [ ] 既存のビジョンロジックが正常に呼び出せること。
