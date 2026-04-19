# User Workflow: 初期設定 & ROI調整

本ドキュメントでは、ユーザーが動画をシステムに読み込ませ、解析範囲（ROI）を調整する際のインタラクションを定義します。

---

## ユーザー体験フロー
ユーザーは、録画した動画が正しくパースされるように、UI上で視覚的にガイドを確認しながら設定を行います。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (UI)
    participant Sys as システム (Backend)

    User->>UI: 解析したい動画ファイルをドラッグ＆ドロップ
    UI->>Sys: 動画のアップロードを開始
    Sys-->>UI: 受付完了、プレビュー準備開始
    UI->>User: 動画の最初のフレームを表示

    Note over User,UI: ROI (Region of Interest) 調整
    User->>UI: 護石詳細ウィンドウの位置に合わせて枠をドラッグ
    UI->>Sys: 指定範囲の切り抜き画像を要求
    Sys-->>UI: 切り抜き済みの拡大画像 (WebP) を返却
    UI->>User: 拡大表示し、文字がボヤけていないか確認を促す

    User->>UI: 「この設定で解析を開始する」をクリック
```

## ユーザーの期待値
- アップロードがスムーズに完了すること。
- ROIを調整した際、即座にプレビュー（拡大図）が表示され、設定が正しいか判断できること。
- 解析開始前に、システム側で動画の読み込みが可能かどうかのフィードバックが得られること。
