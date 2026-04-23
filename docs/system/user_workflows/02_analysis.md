# User Workflow: 非同期解析 & 進捗監視

本ドキュメントでは、解析開始から完了までのユーザー体験と、システムへの期待値を定義します。

---

## ユーザー体験フロー (SSEを活用した通知)
動画のような長時間かかる解析処理において、ユーザーは完了を待つことなく、抽出された順にリアルタイムなフィードバックを受け取ります。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (UI)
    participant Sys as システム (Backend)

    User->>UI: 録画した動画を選択
    UI->>Sys: 動画をアップロード (POST /analyze/video)
    Sys-->>UI: ジョブID発行 (アップロード完了)

    User->>UI: 解析開始を確定 (スクロールペース設定)
    UI->>Sys: 解析ジョブをスタート (POST /analyze/start {analysis_config})
    Sys-->>UI: 解析受付完了
    
    UI->>Sys: リアルタイムイベント監視 (GET /analyze/events SSE)
    Sys-->>UI: Connected
    
    Note over Sys,UI: -- ジョブ進行中 --
    
    Sys-->>UI: [Event: capture_extracted] キャプチャ検知!
    UI->>User: 一覧に「空の護石カード（読取中）」を追加表示
    
    Sys-->>UI: [Event: progress] 進捗更新 (10%...)
    
    Sys-->>UI: [Event: talisman_analyzed] スキル解析完了!
    UI->>User: カードに結果を表示。クリックで手動補正が可能に
    
    Note over User,Sys: ※全体ジョブの完了を待たずに即座に編集可能
    User->>UI: 解析済みカードを修正・保存
    UI->>Sys: PATCH /talismans/{id}
    
    Note over Sys,UI: -- エラー発生時 --
    Sys-->>UI: [Event: analysis_error] 画像不鮮明による抽出失敗
    UI->>User: 当該カードを「エラー」表示に変更 (手動修正待ち)
    
    Sys-->>UI: [Event: job_completed] 全フレームの解析を完了
    UI->>User: 「全体解析が完了しました」と表示
```

## ユーザーの期待値・要件
- **リアルタイム表示**: 今どれくらい進んでいるかのパーセンテージに加えて、動画から護石が見つかった瞬間に画面（一覧）へ反映されること。
- **独立した編集性**: 動画全体の解析完了を待たせることなく、解析が終わった護石カードから順に編集・保存操作が可能になること。
- **柔軟なエラー許容と中断**: 特定のフレームで解析エラーが起きても全体ジョブは止まらないこと。また、ユーザーが解析を途中で「中止」した場合でも、そこまでに抽出が成功した護石リストは保持され、無駄にならないこと。
- **致命的エラーの通知**: 動画ファイル自体が破損しているなど、処理自体を継続できない場合は、即座に全体をストップし理由が通知されること。
- **解析感度の調整**: ユーザーの操作スタイルに合わせて、動画から護石を抽出する「待ち時間（スクロールペース）」や「静止判定の感度」を調整し、誤検知や漏れを最小限に抑えられること。
