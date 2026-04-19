# User Workflow: データ確認 & 手動修正

本ドキュメントでは、抽出されたデータの精度を確認し、ユーザーが手動で微調整を行う際のインタラクションを定義します。

---

## ユーザー体験フロー
ユーザーは、システムの「不完全さ（OCRの誤認）」を補完するために、最小限の工数でデータの正確性を担保します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (UI)
    participant Sys as システム (Backend)

    User->>UI: 解析済み護石一覧を表示
    UI->>Sys: データの取得を要求
    Sys-->>UI: 護石データ一覧（確信度スコア付き）を返却
    
    Note over UI: 自動解析中 (ステータス: processing) のカードは編集ロック状態
    
    loop 全キャプチャの解析開始から完了まで (SSE待機)
        Sys-->>UI: 解析完了イベント受信 (talisman_analyzed)
        UI-->>User: カードのロックを解除、結果を表示
    end
    
    UI->>User: 確信度が低い項目（レア度、スロット、スキル）を赤枠等でハイライト表示
    
    User->>UI: 誤認識箇所を選択 (例: スキル「攻撃 Lv.3」→「攻撃 Lv.2」)
    UI->>User: マスターデータから候補をサジェスト表示
    User->>UI: 正しいデータを選択して保存
    
    UI->>Sys: 修正済みデータを送信
    Sys-->>UI: 更新完了 (ステータスを Valid に更新)
    UI->>User: 「修正を保存しました」とフィードバックを表示
```

## ユーザーの期待値
- システムが「自信がない点」を自動的に教えてくれること。
- 入力補完（サジェスト）により、タイピングの手間が省けること。
- 修正した結果が即座に反映され、データが確定（Valid）したことが明確にわかること。
