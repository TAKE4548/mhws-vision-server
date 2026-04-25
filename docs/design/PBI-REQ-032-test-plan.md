# PBI-REQ-032 実行可能テスト計画

## 1. 自動テスト (CLI Verification)
- **テストファイル**: `tests/test_stillness_detection.py`
- **テストケース**:
    - `test_roi_clipping`: 
        - 入力: 動画解像度 1920x1080, ROI (x=1900, y=1000, w=100, h=100)
        - 期待値: (x=1900, y=1000, w=20, h=80) にクリッピングされること。
    - `test_min_still_frames_calculation`:
        - 入力: FPS=30, scroll_pace=0.3, skip_frames=2
        - 期待値: `min_still_frames = 3` (30 * 0.3 / 3)
    - `test_stillness_trigger_with_clipping`:
        - クリッピングされた領域での差分抽出が正しく動作することの確認。

- **実行コマンド**: `pytest tests/test_stillness_detection.py`

## 2. ツール主導監査 (Tool-Driven Audit)
- **コード監査**: `python <PROJECT_ROOT>\mhws-vision-server\scratch\stillness_audit.py` (新規作成) を実行し、`src/services/task_queue.py` のロジックが AC を満たしているか検証する。

## 3. 手動検証 (Manual Evidence)
- **エビデンス確認**: 
    - `assets/debug/stillness/` ディレクトリに画像が生成されていることを確認。
    - ログに `[DIAGNOSIS] ROI Clipped: ...` のようなメッセージが出力されていることを確認。
