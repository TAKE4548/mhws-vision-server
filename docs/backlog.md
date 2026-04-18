# Project Backlog: MHWs-Vision-Server

This document tracks all requirements, enhancements, and defects for the MHWs-Vision-Server project.

---

## Active Requirements

### REQ-002: PATCH /talismans/{id} — 護石手動修正エンドポイントの実装
- **Type**: enhancement
- **Status**: open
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

### REQ-003: POST /analyze/video — ファイルアップロード対応
- **Type**: enhancement
- **Status**: open
- **Current step**: none
- **Priority**: P1
- **Surface**: `src/api/v1/endpoints/analyze.py`, `src/core/schemas.py`
- **Root Cause**: 現状の `POST /analyze/video` はサーバーローカルの `video_path` 文字列を受け取る設計であり、フロントエンドから動画ファイルを直接アップロードできない。`USER_WORKFLOW.md` Step 1 の「動画ファイルを選択/アップロード」に対応するには `multipart/form-data` でのファイル受信が必要。
- **Requirement**: `POST /api/v1/analyze/video` を `multipart/form-data` 形式のファイルアップロードに対応させる。アップロードされたファイルは一時領域に保存し、解析タスクに引き渡す。
- **Acceptance criteria**:
  - `UploadFile` 型で動画ファイルを受け取れること（`python-multipart` 依存）。
  - アップロードされたファイルをサーバー側の一時ディレクトリに保存し、解析後に削除すること。
  - ファイル形式バリデーション（`.mp4`, `.mov`, `.avi` 等）を行い、不正ファイルには `422 Unprocessable Entity` を返すこと。
  - 既存の `job_id` 発行 + `202 Accepted` のレスポンス形式を維持すること。
- **Design doc**: `docs/system/API_CONTRACT.md`, `docs/system/USER_WORKFLOW.md`

### REQ-004: API 整合性検証 — /docs と API_CONTRACT.md の同期確認
- **Type**: task
- **Status**: open
- **Current step**: none
- **Priority**: P2
- **Surface**: `docs/system/API_CONTRACT.md`, FastAPI `/docs`
- **Root Cause**: `API_CONTRACT.md` に `[Forbidden]` として「FastAPI 自動ドキュメントが本ドキュメントと同期していること」が定められているが、現状では自動検証の仕組みがなく、乖離があってもレビュー時に気づけないリスクがある。
- **Requirement**: FastAPI の OpenAPI スキーマ出力と `API_CONTRACT.md` の定義内容を比較検証するスクリプトまたはテストを整備する。
- **Acceptance criteria**:
  - `pytest` または独立したスクリプトで、`GET /openapi.json` のエンドポイント一覧が `API_CONTRACT.md` の「主要エンドポイント」と一致することを確認できること。
  - CI で自動実行できる形（`pytest` に統合）にすること。
- **Design doc**: `docs/system/API_CONTRACT.md`

<!-- REQ-002, REQ-003, REQ-004 added 2026-04-18 based on USER_WORKFLOW.md gap analysis -->

---

## Completed Requirements

### REQ-001: Backend Server Base & Vision Service Integration
- **Type**: enhancement
- **Status**: done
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
