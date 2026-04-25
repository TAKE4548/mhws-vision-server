---
id: REQ-033
title: "セキュリティリスクへの対応（デバッグ機能制限、CORS厳格化、環境依存情報の修正）"
pbi: REQ-033
tags: ["security", "api"]
---

# REQ-033: セキュリティリスクへの対応 詳細設計

## 1. 目的
`docs/audit_report.md` で指摘されたセキュリティ脆弱性に対応し、システムの堅牢性を高める。
特に、ローカルファイルの任意読み込み、過剰な CORS 許可、およびドキュメント内の個人環境依存情報を排除する。

## 2. 変更概要

### 2.1. デバッグ用エンドポイント `/debug_start` の制限 (AC-1, AC-4)
- **制限内容**:
    - `settings.DEBUG` が `True` の場合のみエンドポイントを有効化する。
    - 入力された `path` が `debug_outputs/` ディレクトリ配下にあることをバリデーションする。
- **実装場所**: `src/api/v1/endpoints/analyze.py`

### 2.2. CORS 設定の厳格化 (AC-2)
- **制限内容**:
    - `allow_origins=["*"]` を廃止。
    - 環境変数 `CORS_ALLOWED_ORIGINS` から許可リストを取得する。未設定の場合は `http://localhost:3000` (開発用デフォルト) のみを許可する。
- **実装場所**: `src/api/main.py`, `src/core/config.py`

### 2.3. 環境依存情報の一般化 (AC-3)
- **修正内容**:
    - `docs/backend/DEVELOPMENT.md` や他のドキュメント、コメントに含まれる絶対パスを相対パスやプレースホルダに置き換える。
- **修正対象**: `docs/backend/DEVELOPMENT.md`

## 3. Impacted Components
- `src.core.config`: 設定項目（`DEBUG`, `CORS_ALLOWED_ORIGINS`）の追加。
- `src.api.main`: Middleware 設定の更新。
- `src.api.v1.endpoints.analyze`: `/debug_start` のロジック更新。
- `docs.backend.DEVELOPMENT`: ドキュメントの一般化。

## 4. API 変更詳細

### `POST /api/v1/analyze/debug_start`
- **Request Body**:
    - `path`: `str` (必須、`debug_outputs/` 内の相対パスを想定)
- **Security**:
    - `DEBUG` モード以外では `404 Not Found` または `403 Forbidden` を返す。
    - ディレクトリトラバーサル対策を講じる。

## 5. データモデル変更
なし
