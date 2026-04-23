# REQ-020: 動画解析感度調整（スクロールペース連動）設計書

## 1. 目的
動画解析において、ユーザーの操作（スクロールペース）に合わせて最適なタイミングで護石情報を抽出できるようにする。
従来の固定フレームスキップから、画面の静止判定に基づく動的な抽出方式に移行する。

## 2. 変更の概要
- API `AnalysisStartRequest` に `analysis_config` パラメータを追加。
- `scroll_pace_seconds` から静止判定に必要な連続フレーム数を自動計算するロジックを実装。
- `TaskManager.run_analysis_task` のループ処理を、フレーム間の差分検知による静止判定ロジックに刷新。

## 3. 技術的仕様

### 3-1. データ構造の変更

#### [MODIFY] `docs/system/openapi.yaml`
`AnalysisStartRequest` に `analysis_config` を追加。

```yaml
AnalysisStartRequest:
  type: object
  properties:
    profile_id:
      type: string
    custom_roi:
      $ref: '#/components/schemas/ROIProfile'
    analysis_config:
      $ref: '#/components/schemas/AnalysisConfig'

AnalysisConfig:
  type: object
  properties:
    scroll_pace_seconds:
      type: number
      format: float
      default: 0.3
      description: "護石1つあたりのスクロール間隔（秒）。静止判定の基準となる。"
    stillness_threshold:
      type: number
      format: float
      default: 0.01
      description: "静止とみなすためのフレーム間差分のしきい値。"
```

#### [MODIFY] `src/core/schemas.py`
Pydanticモデルに上記プロパティを追加。

### 3-2. 解析ロジック (stillness detection)

`src/services/task_queue.py` の `run_analysis_task` 内で実装。

1. **初期化**:
   - `fps = cap.get(cv2.CAP_PROP_FPS)`
   - `min_still_frames = max(1, int(scroll_pace_seconds * fps))`
   - `prev_roi_frame = None`
   - `still_count = 0`

2. **ループ処理**:
   - 現在のフレームからROI（Rarity領域やSkill領域など）をクロップ。
   - 前回のROIフレームとの差分（MSE等）を計算。
   - `diff < stillness_threshold` なら `still_count += 1`。
   - `still_count == min_still_frames` のとき、解析（OCR等）を実行。
   - `diff >= stillness_threshold` なら `still_count = 0` (動きを検知)。

## 4. 影響範囲
- `src/api/v1/endpoints/analyze.py`: リクエストの受け取り。
- `src/services/task_queue.py`: 解析ループのロジック。
- `src/core/schemas.py`: APIスキーマ。

## 5. 考慮事項
- **FPSの取得**: `cv2.CAP_PROP_FPS` が取得できない場合のデフォルト値（30fps等）を考慮する。
- **パフォーマンス**: 毎フレームの差分計算は軽量（ROI領域のみ）にする。
- **重複抽出の防止**: 一度解析した「静止」状態が続いている間は再抽出しない。
