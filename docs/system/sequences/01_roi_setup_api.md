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

    Note over FE,BE: 1. サンプルフレームの取得 (既存Jobまたは基準静止画)
    alt job_id がある場合
        FE->>BE: GET /api/v1/vision/preview?job_id=uuid...
    else job_id がない場合 (初期セットアップ)
        FE->>BE: GET /api/v1/vision/preview (job_id省略)
        Note right of BE: サーバー内のデフォルトサンプルを使用
    end
    BE-->>FE: image/webp (Base Frame)

    Note over FE,BE: 2. 親ROI (Parent Window) のプレビューと確定
    FE->>BE: GET /api/v1/vision/preview?job_id=...&x=100&y=100&w=500&h=800
    BE-->>FE: image/webp (Cropped Window)
    Note left of FE: FE側で親ROI座標を保持

    Note over FE,BE: 3. 子ROI (Children) および 正規化ポイントの調整
    loop 各要素のクロップ確認
        FE->>BE: GET /api/v1/vision/preview?job_id=...&x=120&y=120&w=100&h=50 (相対座標を絶対座標に変換して送信)
        BE-->>FE: image/webp (Item Crop)
    end
    Note left of FE: FE側で RelativeRect 構造を動的に生成

    Note over FE,BE: 4. キャリブレーション設定（プロファイル）の保存
    FE->>BE: POST /api/v1/config/roi/profiles
    Note right of FE: Body: { name: "standard", resolution: {...}, parent_window: {...}, rarity: {...}, slots: [...], skills: [...] }
    BE->>BE: プロファイルをDBに永続化 (ROIConfig)
    BE-->>FE: HTTP 201 Created
    Note left of BE: Response: { data: { profile_id: "uuid-..." } }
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
