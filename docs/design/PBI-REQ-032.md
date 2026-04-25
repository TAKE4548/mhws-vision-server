# REQ-032: 動画解析における静止判定の堅牢化とROI自動調整の実装

## 1. 目的
動画解析において、解像度の違いや ROI 設定の微差に左右されず、正確にお守りを抽出できるように静止判定ロジックと ROI 処理を改善する。

## 2. 詳細設計

### 2-1. ROI 座標の自動クリッピング (AC-3)
ユーザーが設定した ROI（`parent_window` 等）が、実際の動画解像度を超えている場合に、エラーとせずに動画端でクリッピングを行う。

- **実装場所**: `src/services/task_queue.py` の `run_analysis_task` 内。
- **ロジック**:
  ```python
  def clip_rect(x, y, w, h, frame_w, frame_h):
      x = max(0, min(x, frame_w - 1))
      y = max(0, min(y, frame_h - 1))
      w = max(1, min(w, frame_w - x))
      h = max(1, min(h, frame_h - y))
      return x, y, w, h
  ```

### 2-2. 静止判定ロジックの改善 (AC-1, AC-2)
- **監視対象 (AC-1)**: `parent_window` を基準とする。
- **判定秒数の整合性 (AC-2)**: `skip_frames`（将来的な実装含む）を考慮した `min_still_frames` の計算。
  - `min_still_frames = max(1, int((fps * scroll_pace) / (skip_frames + 1)))`
  - ※現状は `skip_frames=0`（全フレーム読み込み）を前提とする。

### 2-3. デバッグ機能の強化 (AC-4)
解析中に静止と判定され、抽出がトリガーされた際の ROI 画像を保存する。

- **保存先**: `assets/debug/stillness/{job_id}_{frame_count}.webp`
- **ログ**: 静止判定の `mean_diff` や閾値を詳細ログに出力する。

## 3. 影響範囲
- `src/services/task_queue.py`: 解析ループのロジック変更。
- `src/services/vision_adapter.py` / `src/services/vision/process.py`: 解析時の ROI クリッピング適用。

## 4. 懸念事項・トレードオフ
- **処理負荷**: ROI 画像の保存は I/O 負荷を伴うため、デバッグモード時のみ、あるいは抽出時のみに限定する。
- **クリッピングの影響**: 大幅にクリッピングされた場合、OCR の精度が低下する可能性があるが、クラッシュするよりはマシと判断。
