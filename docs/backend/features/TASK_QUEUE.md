# Task Queue & Async Workflow Spec

本ドキュメントは、バックグラウンドでの動画解析タスクの実行管理およびその非同期フローについて定義します。

---

## 1. 非同期処理のアーキテクチャ
解析処理は重いため、HTTPリクエスト内で完結させず、非同期タスクとして実行します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Frontend
    participant API as FastAPI (Main)
    participant TQ as TaskManager
    participant DB as SQLite
    participant VS as VisionService

    FE->>API: POST /analyze/video
    API->>DB: Jobレコード作成 (status: pending)
    API->>TQ: 背景タスク登録
    API-->>FE: Job ID を返却 (202 Accepted)

    Note over TQ,VS: 非同期処理実行 (静止判定ループ)
    TQ->>DB: ステータス更新 (status: processing)
    loop 各フレーム解析
        Note over TQ: フレーム間差分検知 (stillness check)
        alt 静止状態が一定時間継続
            TQ->>VS: フレーム解析実行 (OCR)
            TQ->>DB: 進捗更新 (progress: N.N)
        end
    end
    TQ->>DB: 結果保存 & ステータス更新 (status: completed)
```

## 2. 実装クラス: `TaskManager`
`src/services/task_queue.py` に実装された `TaskManager` は以下の責任を持ちます。

1. **ジョブのライフサイクル管理**: DB上の `JobModel` の状態遷移を責務とします。
2. **進捗追跡**: 解析パイプラインから報告される進捗を DB へ同期します。
3. **エラーキャプチャ**: 実行中の例外をキャッチし、DBにエラーメッセージを記録した上でジョブを `failed` 状態にします。

## 3. 並列実行とスケーラビリティ
- 現状の実装はシングルの Python プロセス内での `BackgroundTasks` に限定されています。
- 将来的なスケーリング（複数サーバー構成）が必要な場合は、Redis 等のブローカーを用いた Celery または RQ への移行を検討します。

---

## 4. 静止判定ロジック (Stillness Detection)
解析効率を上げ、誤検知を防ぐため、動画の「静止判定」に基づいた抽出制御を行っています。

### パラメータ
- **`scroll_pace_seconds`**: 護石が切り替わる際の静止時間。デフォルトは 0.3s。
- **`stillness_threshold`**: フレーム間の ROI 差分のしきい値。デフォルトは 0.01。
- **`min_still_frames`**: `FPS * scroll_pace_seconds` で算出される、抽出に必要な最小連続静止フレーム数。

### アルゴリズム
1. 前後のフレームから ROI 領域（通常は Rarity 等の動きの少ない領域）を抽出。
    - **Note**: ROIの座標計算には `ROI Profile` の `parent_window` オフセットが正しく加算されます（REQ-031で修正済み）。
2. `cv2.absdiff` を用いて差分を計算し、平均輝度変化が `stillness_threshold` 以下なら「静止」とみなす。
3. 静止状態が `min_still_frames` 以上継続し、かつその「停止」イベント内で未抽出の場合に OCR 解析を実行する。
4. 一度動き（差分 > しきい値）を検知するとカウンタをリセットする。

## 5. [Forbidden] 事項
- **Blocking Input**: メインスレッドでファイルI/Oの完了を待機しないこと（`aiofiles` 等を用いた非同期I/Oの徹底）。
- **Silent Failures**: バックグラウンドタスク内で発生したエラーをログ出力せず、またはDBに記録せずに終了させること。
