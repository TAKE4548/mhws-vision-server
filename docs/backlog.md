## Status Definitions
- **`new`**: Newly registered requirement. Pending BA analysis. Transition to `ready` via `/wish`.
- **`ready`**: Requirements/AC confirmed by BA. Ready for architectural design. Transition to `in-progress` via `/dev-design`.
- **`in-progress`**: Under active development/implementation. Requires tasks in `.ai-backlog.md`. Transition to `done` via `/dev-verify`.
- **`escalated`**: Blocked or needs re-evaluation (Human/BA intervention required). Re-analyze via `/wish`.
- **`done`**: Fully implementation and verified by integration tests.

---

## Active Requirements

### REQ-013: ROIキャリブレーションAPIシーケンスと実装の整合・連携
- **Type**: bug
- **Status**: done (2026-04-19)
- **Priority**: P0 / Critical
- **Progress Log**:
  - [x] Step 8: Walkthrough & Closure (2026-04-19) - REQ-013 completed
- **Surface**: `src/api/v1/endpoints/config.py`, `src/api/v1/endpoints/vision.py`
- **Root Cause**: Interaction Design - 既存のシステム設計が粗末でE2Eエラーが多発し、メインの解析ワークフローを動かす前提となるROI設定シーケンスが正常に機能していない。
- **Requirement**: `01_roi_setup.md` および `01_roi_setup_api.md` で再定義されたイベントワークフロー・APIシーケンスに沿って、バックエンドの実装（API、状態管理）を修正・整合させる。
- **Acceptance criteria**:
  - `01_roi_setup_api.md` で定義されたAPIリクエスト/レスポンス仕様にバックエンドが完全に準拠すること。
  - ROI設定フローがE2Eテストでエラーなく完走し、後続のメイン解析ワークフローへ正常に繋がること。
- **Completed At**: 2026-04-19
- **Design doc**: `docs/system/user_workflows/01_roi_setup.md`, `docs/system/sequences/01_roi_setup_api.md`

### REQ-014: メイン解析APIシーケンス（SSE・非同期）と実装の整合・連携
- **Type**: enhancement
- **Status**: done (2026-04-19)
- **Priority**: P0 / Critical
- **Surface**: `src/api/v1/endpoints/analyze.py`, `src/services/task_queue.py`
- **Root Cause**: Interaction / Information Design - 既存の非同期解析の実装が不完全（SSEの実装漏れ、キャンセル処理の欠落等）であり、リアルタイムな状態管理やリカバリを要求する最新のシーケンス設計と乖離している。
- **Requirement**: `02_analysis.md` および `02_analysis_api.md` で設計されたシーケンス（アップロードと解析開始の分離、SSEによる進捗・結果ストリーム通知、キャンセル・リカバリ処理）をバックエンドに実装・整合させる。
- **Acceptance criteria**:
  - `POST /api/v1/analyze/start/{job_id}` でプロファイル情報を付与して解析を開始できること。
  - `GET /api/v1/analyze/events/{job_id}` でSSEストリームを通じたイベント（`progress`, `talisman_analyzed`, `job_completed` 等）を受け取れること。
  - `POST /api/v1/analyze/cancel/{job_id}` で的確にバックグラウンドタスクが破棄されること。
- **Design doc**: `docs/system/user_workflows/02_analysis.md`, `docs/system/sequences/02_analysis_api.md`

### REQ-015: バックエンド単体動作・シーケンス検証用ドライバの実装
- **Type**: enhancement
- **Status**: done (2026-04-19)
- **Priority**: P1
- **Surface**: `tools/e2e_driver.py`
- **Root Cause**: Interaction Design - バックエンドとフロントエンドが分離しており、SSEや複数エンドポイントに跨る複雑なAPIシーケンスを手軽に検証する手段がない。結果としてE2Eテストに依存し、エラー発生時にフロント/バックの責任境界の切り分け工数が激増している。
- **Requirement**: OpenAPI仕様や設計済みシーケンス（ROI設定・非同期解析等）の通りにバックエンドが単独で正しく動作するかを、フロントエンドUIを介さずに programmatic に実行・確認・検証できるスタブ・ドライバ（スクリプトまたはテストハーネス）を作成する。
- **Acceptance criteria**:
  - フロントエンドを起動せずに、バックエンドのコンソール上またはスクリプト実行のみで複雑なシーケンス（SSE受信やファイルアップロードの完走）がテストできること。
  - バックエンド開発完了時の動作保証、およびE2Eエラー時の原因切り分け用ツールとして機能すること。
- **Completed At**: 2026-04-19
- **Design doc**: none

### REQ-016: PaddleOCR 実行環境の安定化（Windows/oneDNN対応）
- **Type**: maintenance
- **Status**: done (2026-04-19)
- **Priority**: P1 / High
- **Surface**: `src/vision/ocr_provider.py`, `src/api/main.py`, `requirements.txt`
- **Root Cause**: Environment/Library Compatibility - PaddleOCR 3.x (PaddleX) が Windows 環境で oneDNN 使用時に内部エラーを吐く問題があり、実動画での解析が不安定。2.x系へのダウングレード、あるいは Linux (Docker) 環境への完全移行を検討・実施する。
- **Completed At**: 2026-04-19

### REQ-017: OpenAPI 3.1.0 スキーマ整合性の向上
- **Type**: enhancement
- **Status**: done (2026-04-20)
- **Priority**: P1 / High
- **Surface**: `src/core/schemas.py`, `src/api/v1/endpoints/config.py`
- **Root Cause**: Interaction Design - Orval 等のツールによるフロントエンドクライアント生成において、現在の Pydantic モデルの定義（任意長リスト、Union 等）が OpenAPI 3.1.0 の期待する型定義と一部乖離しており、型安全性の低下やランタイムエラーの原因となっている。
- **Requirement**: OpenAPI 3.1.0 の仕様およびフロントエンドの要求に合わせ、Pydantic モデルを厳密化する（特にスロット/スキル数の固定化、Resolutionモデルの独立など）。
- **Acceptance criteria**:
    - `ROIProfile` の `slots` および `skills` が常に3要素であることを `Field` 制約で保証すること。
    - 解像度定義を `Resolution` モデルに独立させ、再利用可能にすること。
    - `ValidationStatus` に `processing` 状態を追加し、非同期処理中の整合性を保つこと。
    - `tests/test_schema_alignment.py` により、上記制約が正しく機能することを検証すること。
- **Completed At**: 2026-04-20
- **Design doc**: none

### REQ-018: OpenAPI 3.1.0 スキーマとの再同期（custom_roi対応および整合性向上）
- **Type**: enhancement / maintenance
- **Status**: done (2026-04-23)
- **Priority**: P1 / High
- **Surface**: `src/core/schemas.py`, `src/api/v1/endpoints/analyze.py`, `src/services/task_queue.py`, `src/api/v1/endpoints/vision.py`
- **Root Cause**: Interaction Design - フロントエンド主導で `openapi.yaml` が更新され、プロファイルを保存せずに解析を開始する `custom_roi` 等の新しいユースケースが定義されたが、バックエンドの実装がそれに追従できていない（ドリフトが発生している）。
- **Requirement**: 最新の `docs/system/openapi.yaml` に基づき、バックエンドのスキーマ定義およびエンドポイント実装を修正・整合させる。
- **Acceptance criteria**:
    - `POST /api/v1/analyze/start/{job_id}` が `profile_id` または `custom_roi` のいずれかを受け取れること。
    - `custom_roi` 指定時に、DBにプロファイルを永続化せず直接その座標を用いて解析が実行されること。
    - `vision/prepare` の `job_id` 返却や `TalismanOut` の `slots_crop_b64` 等、仕様と実装の不一致を解消すること。
- **Completed At**: 2026-04-23
- **Design doc**: `docs/system/openapi.yaml`

### REQ-007: ROIプレビューAPIの実装
- **Type**: enhancement
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P0 / Critical
- **Surface**: `src/api/v1/endpoints/vision.py`, `src/vision/image_processor.py`
- **Root Cause**: 分離版システムにおいて、認識範囲（ROI）が正しく設定されているかを確認する手段がない。
- **Requirement**: 指定された座標に基づき、動画フレームからの切り抜き画像を返すエンドポイントを実装する。
- **Acceptance criteria**:
  - `GET /api/v1/vision/preview` (または相当) が切り抜き画像（PNG/JPG）を返すこと。
  - フロントエンドから座標パラメータを受け取れること。
- **Design doc**: `docs/system/feature_migration_plan.md`

### REQ-008: MasterMatcher自動補正ロジックの統合
- **Type**: enhancement
- **Status**: done (2026-04-18)
- **Current step**: none
- **Priority**: P0 / Critical
- **Surface**: `src/vision/master_matcher.py`, `src/services/`
- **Root Cause**: OCR結果の誤読（類似文字の混同）により、認識データの信頼性が低い。
- **Requirement**: 静的マスタデータ（スキルリスト）を用いた類似度計算による自動補正機能を統合する。
- **Acceptance criteria**:
  - OCR後のスキル名がマスタデータ内の正解ラベルに自動変換されること。
  - 変換の信頼度（Confidence）が計算・付与されること。
- **Completed At**: 2026-04-18
- **Design doc**: `docs/system/feature_migration_plan.md`

### REQ-009: ゲーム仕様に基づく論理バリデーション
- **Type**: enhancement
- **Status**: ready
- **Priority**: P1
- **Surface**: `src/vision/validation.py`
- **Root Cause**: 入手不可能な組み合わせ（例：レア度に対して多すぎるスロット）が登録されるリスクがある。
- **Requirement**: レア度、スロット、スキルレベルの相関関係をチェックするバリデーション層を設ける。
- **Acceptance criteria**:
  - 論理矛盾がある場合に `validation_status` を `error` に更新すること。
- **Design doc**: `docs/system/feature_migration_plan.md`

### REQ-010: 解析補助用テンプレート管理機能
- **Type**: enhancement
- **Status**: ready
- **Priority**: P2
- **Surface**: `src/api/v1/endpoints/admin.py`
- **Root Cause**: スロットアイコン等のテンプレート画像を手動で管理するのが困難。
- **Requirement**: テンプレート画像の抽出・更新をAPI経由で行える仕組みを構築する。
- **Acceptance criteria**:
  - 新規テンプレートのアップロードおよび現行テンプレートのプレビューが可能であること。
- **Design doc**: `docs/system/feature_migration_plan.md`

### REQ-011: 確定データの外部エクスポート機能
- **Type**: enhancement
- **Status**: ready
- **Priority**: P2
- **Surface**: `src/api/v1/endpoints/export.py`
- **Root Cause**: 抽出したデータを外部シミュレーター（MHWスキム等）で利用する手段がない。
- **Requirement**: 汎用的な形式（JSON/CSV）でのデータ出力機能を実装する。
- **Acceptance criteria**:
  - 選択した護石データを指定形式でダウンロード可能であること。
- **Design doc**: `docs/system/feature_migration_plan.md`

### REQ-012: [拡張] ROIプロファイル管理
- **Type**: enhancement
- **Status**: ready
- **Priority**: P2
- **Surface**: `src/db/models.py`, `src/api/v1/endpoints/config.py`
- **Root Cause**: ユーザーや動画環境ごとに最適なROIが異なるが、現状は固定設定のみ。
- **Requirement**: ROI設定を名前付きプロファイルとしてDBに保存・呼び出し可能にする。
- **Acceptance criteria**:
  - ユーザーごとに複数のROI設定を保存・削除できること。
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
  - `openapi.yaml` の共通レスポンス形式 `CommonResponse[TalismanOut]` に準拠していること。
  - `pytest` による正常系・異常系テストがパスすること。
- **Design doc**: `docs/system/openapi.yaml`, `docs/system/USER_WORKFLOW.md`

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
- **Design doc**: `docs/system/openapi.yaml`, `docs/system/USER_WORKFLOW.md`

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
