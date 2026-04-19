# Database Schema Spec

本ドキュメントは、MHWs Talisman Vision バックエンドで使用されるデータベース（SQLite）のスキーマ構成を定義します。

---

## 1. 概要
- **ORM**: SQLAlchemy 2.0 (Async)
- **Database**: SQLite (SQLAlchemy `DATABASE_URL` 経由で管理)

## 2. テーブル定義

### 1. `analysis_jobs` (解析ジョブ管理)
動画解析の全体的な状態を管理します。

| Column | Type | Description |
| :--- | :--- | :--- |
| `job_id` | `VARCHAR` (PK) | UUID形式のジョブ識別子 |
| `video_path` | `VARCHAR` | アップロードされた動画の保存パス |
| `profile_id` | `VARCHAR` (FK) | 解析に使用するROIプロファイルのID |
| `status` | `VARCHAR` | `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED` |
| `progress` | `FLOAT` | 0.0 〜 1.0 の進捗率 |
| `message` | `TEXT` | 処理状況やエラー内容のテキスト |
| `created_at` | `DATETIME` | 作成日時 |
| `updated_at` | `DATETIME` | 最終更新日時 |

### `talismans` (解析済み護石データ)
抽出された護石情報とそのバリデーション状態を保持します。

| カラム名 | 型 | 説明 |
| :--- | :--- | :--- |
| `id` | Integer (PK) | 自動インクリメントID |
| `capture_id` | String (UI) | フロントエンドと共有する一意識別子。インデックスあり |
| `job_id` | String (FK) | 生成元のジョブID。インデックスあり |
| `rarity` | Integer | レア度 |
| `slots` | JSON (List[int]) | スロット構成（例: `[3, 2, 1]`） |
| `skills` | JSON (List[obj]) | スキルリスト（名称、レベル、確信度） |
| `confidence` | Float | 護石全体の確信度 (0.0 - 1.0) |
| `validation_status` | String | 状態 (`valid`, `needs_selection`, `error`) |
| `created_at` | DateTime | データ作成日時 |

## 3. インフラ構成
- **Connection Management**: `src/db/database.py` において、`create_async_engine` および `async_sessionmaker` を用いて非同期セッションを管理します。
- **Migration**: 現時点では起動時の `Base.metadata.create_all` による自動生成を行っています。将来的な変更は Alembic の導入を検討します。
