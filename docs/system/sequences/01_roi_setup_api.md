# System Sequence: 初期設定 & ROI調整 (API)

本ドキュメントでは、初期設定フェーズにおけるフロントエンド(FE)とバックエンド(BE)間の API による情報のやり取りを定義します。

---

## API シーケンス
本フローでは、動画ファイルのアップロードと、ROIプレビュー画像の取得の整合性を確認します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (FastAPI)
    participant VS as Vision Engine (CV)

    Note over FE,BE: 1. 動画ファイルのアップロード
    FE->>BE: POST /api/v1/analyze/video (Multipart/Form-Data)
    Note right of FE: Body: { video: File }
    BE->>BE: ファイルを一時保存 (src/data/uploads/)
    BE->>BE: Jobレコード作成 (DB)
    BE-->>FE: HTTP 202 Accepted
    Note left of BE: Response: { data: { job_id: "uuid-..." } }

    Note over FE,BE: 2. ROIプレビューの反映
    loop ユーザーが座標を変更する度に実行
        FE->>BE: GET /api/v1/vision/preview?job_id=...&x=10&y=20&w=200&h=100
        BE->>VS: 指定された job_id の動画からフレーム抽出
        VS-->>BE: ndarray (Image Data)
        BE->>BE: crop (x,y,w,h) & transform to WebP
        BE-->>FE: image/webp (Binary Data)
    end
```

## OpenAPI 仕様との整合性チェック
- [x] `POST /analyze/video`: `multipart/form-data` 形式で動画ファイルを受け取り、`job_id` を返却する仕様と一致。
- [x] `GET /vision/preview`: クエリパラメータ（x, y, w, h, job_id）を受け取り、バイナリ画像を返却する仕様と一致。
- [ ] 懸念事項: 特になし。プレビュー時の `timestamp_ms` のデフォルト値(0)が実装とOpenAPIで整合していることを確認済み。
