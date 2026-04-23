# PBI-018 テスト計画

## 1. 検証シナリオ

### 1.1 スキーマ整合性テスト
- **目的**: Pydantic モデルが `openapi.yaml` の定義と完全に一致しているか確認する。
- **項目**:
    - `AnalysisStartRequest` が `profile_id` または `custom_roi` のいずれか、または両方（バリデーションで弾くか検討）を受け取れること。
    - `ROIProfile` の `slots`, `skills` が 3 要素未満/超過でエラーになること。

### 1.2 `custom_roi` による解析実行テスト (E2E)
- **目的**: DBに保存されていないROI設定を用いて、正常に解析イベントが発行されるか確認する。
- **手順**:
    1. 動画をアップロードし `job_id` を取得。
    2. `custom_roi` オブジェクトを含めた `POST /analyze/start/{job_id}` を実行。
    3. SSEイベント (`capture_extracted`, `talisman_analyzed`) が正しく流れることを確認。
    4. 結果の `image_url` 等が正しい座標で切り抜かれていることを（目視またはログで）確認。

### 1.3 既存プロファイル ID による解析実行テスト
- **目的**: `profile_id` 指定時の後方互換性が維持されているか確認する。

## 2. 自動テスト (`pytest`)
- `tests/test_schema_alignment.py` (新規または更新): モデル定義の検証。
- `tests/test_analyze_custom_roi.py` (新規): `custom_roi` を用いたモック解析テスト。

## 3. 手動検証
- `e2e_driver.py` を更新し、`custom_roi` パラメータを送信するオプションを追加して検証。
