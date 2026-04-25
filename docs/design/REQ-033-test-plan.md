# REQ-033: セキュリティリスクへの対応 テストプラン

## 1. ユニットテスト / 統合テスト

### 1.1. CORS 設定の検証
- **テストケース ID**: TEST-033-01
- **検証内容**: `CORS_ALLOWED_ORIGINS` に設定されたドメインのみがアクセス可能であること。
- **実行コマンド**: `pytest tests/test_security.py::test_cors_restrictions`
- **期待結果**:
    - 許可された Origin からの `OPTIONS` リクエストに対して `Access-Control-Allow-Origin` が返ること。
    - 未許可の Origin からのリクエストが拒否されること。

### 1.2. `/debug_start` エンドポイントの制限検証
- **テストケース ID**: TEST-033-02
- **検証内容**: `DEBUG=False` の時にエンドポイントが利用不能であること。
- **実行コマンド**: `pytest tests/test_security.py::test_debug_endpoint_disabled_in_production`
- **期待結果**: `404` または `403` が返ること。

### 1.3. ディレクトリトラバーサル防止の検証
- **テストケース ID**: TEST-033-03
- **検証内容**: `debug_outputs/` 以外のパスを指定した場合にエラーとなること。
- **実行コマンド**: `pytest tests/test_security.py::test_debug_endpoint_path_validation`
- **期待結果**:
    - `path="../../etc/passwd"` 等の指定に対して `400 Bad Request` が返ること。
    - `debug_outputs/test.mp4` 等の正当なパスは受理されること。

## 2. マニュアル検証 (CLI)

### 2.1. ドキュメント内の絶対パス確認
- **実行コマンド**: `grep -r "C:/" docs/` (Windows の場合は `findstr /s "C:/" docs\*`)
- **期待結果**: ヒットしないこと（またはプロジェクトに関係のない正当な理由があるもののみ）。
