# System Sequence: 階層型ROIキャリブレーション (API)

本ドキュメントでは、詳細なROIキャリブレーション時におけるフロントエンド(FE)とバックエンド(BE)間の API によるインタラクションを定義します。

---

## API シーケンス
キャリブレーションは、親ROIから始まり、段階的に詳細なパラメータ（子ROI、正規化ポイント）を確定させるフローです。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (FastAPI)
    participant VS as Vision Engine (CV)

    Note over FE,BE: 1. エントリー（プロファイル一覧からの選択）
    FE->>BE: GET /api/v1/config/roi/profiles
    BE-->>FE: プロファイル一覧

    Note over FE,BE: 2. コンテキスト識別子の確定
    alt [Path A] 既存修正
        Note left of FE: 保存済み profile_id を使用
    else [Path B] 新規動画
        FE->>BE: POST /api/v1/vision/prepare (file, timestamp_ms)
        BE->>BE: 一時的な job_id を発行
        BE-->>FE: HTTP 201 (job_id, reference_image_url)
    else [Path C] 解析から遷移
        Note left of FE: すでに保持している job_id, timestamp_ms を使用
    end

    Note over FE,BE: 3. ROI 調整 (プレビューループ)
    loop 枠の位置調整
        FE->>BE: GET /api/v1/vision/preview (job_id OR profile_id, timestamp_ms, x, y...)
        BE->>VS: ソース（動画フレーム or 参照画像）を指定してクロップ
        VS-->>BE: image/webp
        BE-->>FE: プレビュー表示
    end

    Note over FE,BE: 4. 保存・永続化
    FE->>BE: POST/PUT /api/v1/config/roi/profiles
    Note right of FE: Body: { ..., job_id?: string, timestamp_ms?: number }
    Note right of BE: job_id指定あり：抽出したフレームを reference_image として永続化
    Note right of BE: job_id指定なし：既存の参照画像パスを維持
    BE-->>FE: HTTP OK
```

## OpenAPI 仕様との整合性チェック
- [x] `GET /vision/preview`: 任意の矩形座標でプレビュー画像を取得できるため、階層構造のどのステップでも利用可能。
- [x] `POST /config/roi/profiles`: シーケンスの最終的な保存操作に対応。`ROIProfile` スキーマと一致。

---

## 実装上の注意
- **座標変換**: API (`GET /vision/preview`) は常に絶対座標を受け取るため、フロントエンド側で「親ROI(Canvas)上の座標」を「動画全体の絶対座標」に変換してリクエストを投げる必要があります。
- **レスポンス速度**: キャリブレーション中はプレビュー要求が頻発するため、`Vision Engine` によるフレーム抽出は高速である必要があります。
- **プロファイルの保存**: 
    - ユーザー作成のプロファイルはDBに保存されます。
    - システム標準（デフォルト）のプロファイルは `src/data/roi_profiles/` 配下に JSON 形式で静的に保持され、起動時に読み込まれます。
