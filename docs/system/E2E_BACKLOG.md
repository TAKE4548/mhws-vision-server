# System E2E Backlog

このファイルはシステム全体の「ユーザー体験の貫通」状況を管理する Single Source of Truth (SSoT) です。
フロントエンドとバックエンドの双方が「検証ゲート」を通過して初めて、実機での結合検証へ進むことができます。

## ステータス定義
- **`[DRAFT]`**: シナリオ定義中。
- **`[ISOLATION-DEV]`**: フロント・バックで並行して単体検証を実施中。
- **`[READY-FOR-INTEGRATION]`**: FE (Stub) と BE (Driver) の両方が Pass した状態。
- **`[INTEGRATING]`**: 実機での結合・デバッグ（`/e2e-debug`）実施中。
- **`[VERIFIED]`**: 正常系・異常系ともに実機で貫通を確認。
- **`[BLOCKED]`**: 仕様上の欠陥により開発不能。仕様見直しが必要。

---

## 2026-04 シナリオ

### [E2E-001] ROIキャリブレーションから解析完了までの基本ワークフロー
- **Status**: `[ISOLATION-DEV]`
- **Gates**:
    - [ ] **Frontend (Stub)**: ROI設定画面のUI、および解析開始リクエストの形式が仕様通りか（Stubモードで確認）
    - [ ] **Backend (Driver)**: `e2e_driver.py` を用い、ROIプロファイル作成〜SSEイベント送信〜結果取得までが仕様通りか
- **Integration**:
    - [ ] **Full-E2E**: 実際の動画を使用し、フロントエンドから解析を完遂できるか
- **Related REQs**: REQ-013, REQ-014, REQ-015

### [E2E-002] 解析のキャンセルと状態リセット
- **Status**: `[DRAFT]`
- **Gates**:
    - [ ] **Frontend (Stub)**: キャンセルボタンの挙動とイベントハンドリング
    - [ ] **Backend (Driver)**: キャンセルAPI呼び出しによるタスク停止とSSE通知
- **Integration**:
    - [ ] **Full-E2E**: ユーザー操作によるキャンセルが即座に反映され、再解析が可能か

### [E2E-003] メインワークフローの結合疎通確認
- **Status**: `[READY-FOR-INTEGRATION]`
- **Gates**:
    - [ ] **Frontend (Stub)**: Stubモードでの動画アップロード〜進捗表示〜結果取得のフロー検証
    - [ ] **Backend (Driver)**: `e2e_driver.py` によるアップロード〜SSE完了までの自動検証
    - [x] **Backend (Logic)**: スクロールペースに連動した静止判定による抽出ロジックの検証
- **Integration**:
    - [x] **Full-E2E**: 動画アップロード、進捗リアルタイム反映、結果一覧レンダリング、手動修正の同期、ROIプレビュー表示の完遂
- **Related REQs**: REQ-005, REQ-006, REQ-011 (Migrated), REQ-015, REQ-029, REQ-020

### [E2E-004] ROIプロファイルの高度な管理と維持 [Priority: HIGH]
- **Status**: `[DRAFT]`
- **Goal**: 一度作成したキャリブレーション結果を、異なる動画や環境で再利用・メンテナンス可能にする。
- **Gates**:
    - [x] **Backend**: プロファイルの上書き保存(PUT)、削除(DELETE) APIの実装
    - [x] **Backend**: プロファイルへのメタデータ（説明、参照画像URL等）付与
    - [x] **Backend**: OpenAPI 3.1.0 準拠の厳密なバリデーション（スロット数等）の検証
    - [ ] **Frontend**: プロファイル管理UI（名前変更・整理）の実装
- **Related REQs**: REQ-013, REQ-017, Roadmap-Backend-1

### [E2E-005] ROIキャリブレーションの精度自動検証と補助 [Priority: LOW]
- **Status**: `[DRAFT]`
- **Goal**: サーバー側の画像処理能力を活用し、手動設定のミスを未然に防ぐ。
- **Gates**:
    - [ ] **Backend**: 認識テスト(Dry-run) API：指定フレームに対してOCR結果を即時返却
    - [ ] **Backend**: 基準色自動抽出 API：座標指定により背景・テキスト代表色を算出
    - [ ] **Backend**: 解像度自動スケーリング：動画サイズに合わせた座標正規化ロジック
    - [ ] **Frontend**: Dry-run結果のプレビュー表示、スポイト自動補完の連携
- **Related REQs**: Roadmap-Backend-2, 3, 4
