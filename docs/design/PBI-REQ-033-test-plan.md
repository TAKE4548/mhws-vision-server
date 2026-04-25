# PBI-REQ-033: セキュリティリスクへの対応 テスト計画

## 1. 自動テスト (CLI Verification)

### 1.1 CORS 設定の検証
- **コマンド**: `pytest tests/test_security.py::test_cors_policy`
- **期待値**: 
    - 許可されたドメインからのリクエストが `200 OK` となり、`Access-Control-Allow-Origin` ヘッダーが含まれること。
    - 未許可のドメインからのリクエストが `403 Forbidden` またはヘッダー欠落となること。

### 1.2 `/debug_start` エンドポイントの制限検証
- **コマンド**: `pytest tests/test_security.py::test_debug_start_security_disabled_in_prod` および `test_debug_start_security_path_traversal`
- **期待値**:
    - `DEBUG=False` の場合に `404 Not Found` が返ること。
    - `DEBUG=True` の場合でも、`debug_outputs/` ディレクトリ外のパス指定（例: `../../secrets.txt`, `C:/Windows/system32/config/SAM`）に対して `400 Bad Request` が返ること。

## 2. ツール主導監査 (Tool-Driven Audit)
- **静的解析**: 
    - Windows: `findstr /s "C:/" docs\*`
    - Bash: `grep -r "C:/" docs/`
- **期待値**: ドキュメント内に絶対パスが存在しないこと。

## 3. ブラウザ検証 (Browser Agent Verification)
- **対象URL**: `http://localhost:8000/docs`
- **操作手順**:
    1. `/api/v1/analyze/debug_start` エンドポイントが表示されていないことを確認（`include_in_schema=False` のため）。
    2. もし表示されている場合は、不適切なパスを入力して `400` エラーが返ることを確認。
- **判定基準 (Assertion)**: 開発者以外の環境で不用意にデバッグ機能が露出・悪用されないこと。
