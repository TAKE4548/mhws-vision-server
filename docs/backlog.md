# Project Backlog: MHWs-Vision-Server

This document tracks all requirements, enhancements, and defects for the MHWs-Vision-Server project.

---

## Active Requirements

### REQ-006: 護石認識エンジンの機能完全移植 (Phase 2)
- **Type**: enhancement
- **Status**: todo
- **Priority**: P1
- **Surface**: `src/api/v1/endpoints/vision.py`, `src/vision/`, `src/services/`
- **Root Cause**: 旧モノリス版で実装されていた「ROIプレビュー」「自動補正」「バリデーション」等の高度な機能が分離版バックエンドで未実装。
- **Requirement**: 旧リポジトリのロジックを FastAPI エンドポイントおよび Service 層へ移植する。
- **Acceptance criteria**:
  - `BE-V1`: ROIプレビューAPIが動作し、指定座標の画像を返すこと。
  - `BE-V2`: OCR結果が静的マスタデータに基づき自動補正されること。
  - `BE-V3`: レア度/スロット等のゲーム仕様バリデーションが機能すること。
  - `BE-V4`: 解析補助用テンプレート管理ができること。
  - `BE-V5`: 確定データの外部エクスポート機能が動作すること。
  - `BE-V6`: [拡張] ROIプロファイル管理（DB保存）の構造が準備されていること。
- **Design doc**: `docs/system/feature_migration_plan.md`


### REQ-002: PATCH /talismans/{id} — 護石手動修正エンドポイントの実装
- **Type**: enhancement
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P1
- **Surface**: `src/api/v1/endpoints/talismans.py`, `src/services/task_queue.py`, `src/db/`
- **Root Cause**: `USER_WORKFLOW.md` Step 3 に定義された「手動バリデーション」フローにおいて、`PATCH /api/v1/talismans/{id}` エンドポイントが API_CONTRACT に記載されているが未実装。フロントエンドから修正データを保存する手段がない。
- **Requirement**: 護石の `rarity`, `slots`, `skills`, `validation_status` を部分更新できる `PATCH` エンドポイントを実装する。
- **Acceptance criteria**:
  - `PATCH /api/v1/talismans/{id}` がリクエストボディを受け取り、DBを更新して更新後の `TalismanOut` を返すこと。
  - 存在しない `capture_id` に対しては `404 Not Found` を返すこと。
  - `API_CONTRACT.md` の共通レスポンス形式 `CommonResponse[TalismanOut]` に準拠していること。
  - `pytest` による正常系・異常系テストがパスすること。
- **Design doc**: `docs/system/API_CONTRACT.md`, `docs/system/USER_WORKFLOW.md`

### REQ-005: 内部インポート不備の修正 — Vision モジュールのモジュール化対応
- **Type**: bug
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P1
- **Surface**: `src/vision/inference_engine.py`, `src/vision/pipeline.py` 等
- **Root Cause**: `src/vision/` 以下の内部インポートが絶対パス（`vision.`）で記述されており、FastAPI サーバーから `src.vision` として呼び出した際に `ModuleNotFoundError: No module named 'vision'` が発生する。
- **Requirement**: `src/vision/` 内のインポートを相対パスまたは `src.vision.` 形式に統一し、サーバー起動を可能にする。
- **Acceptance criteria**:
  - `uvicorn src.api.main:app` でサーバーがエラーなく起動すること。
  - `tests/test_analyze.py` がモックなしでパスすること。
- **Completed At**: 2026-04-18
- **Design doc**: none

<!-- REQ-005 completed 2026-04-18 -->

---

## Completed Requirements

### REQ-003: POST /analyze/video — ファイルアップロード対応
- **Type**: enhancement
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P1
- **Surface**: `src/api/v1/endpoints/analyze.py`, `src/core/schemas.py`, `src/services/task_queue.py`
- **Root Cause**: 現状の `POST /analyze/video` はサーバーローカルの `video_path` 文字列を受け取る設計であり、フロントエンドから動画ファイルを直接アップロードできない。`USER_WORKFLOW.md` Step 1 の「動画ファイルを選択/アップロード」に対応するには `multipart/form-data` でのファイル受信が必要。
- **Requirement**: `POST /api/v1/analyze/video` を `multipart/form-data` 形式のファイルアップロードに対応させる。アップロードされたファイルは一時領域に保存し、解析タスクに引き渡す。
- **Acceptance criteria**:
  - `UploadFile` 型で動画ファイルを受け取れること。
  - アップロードされたファイルをサーバー側の一時ディレクトリに保存し、解析後に削除すること。
  - ファイル形式バリデーションを行い、不正ファイルには `422` を返すこと。
  - 既存の `job_id` 発行形式を維持すること。
- **Completed At**: 2026-04-18
- **Design doc**: `docs/system/API_CONTRACT.md`, `docs/system/USER_WORKFLOW.md`

### REQ-001: Backend Server Base & Vision Service Integration
- **Type**: enhancement
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P1
- **Surface**: Initial backend setup for decoupled architecture.
- **Root Cause**: Need a standardized FastAPI server to host vision logic.
- **Requirement**: Establish a FastAPI project with async vision integration.
- **Acceptance criteria**:
  - FastAPI server starts successfully.
  - `/vision` endpoints are integrated.
  - Unit tests for vision service pass.
- **Design doc**: none
- **Completed At**: 2026-04-18

---

## Archive / Icebox

| ID | Title | Status | Reason |
| :--- | :--- | :--- | :--- |
