# User Workflow: 非同期解析 & 進捗監視

本ドキュメントでは、解析開始から完了までのユーザー体験と、システムへの期待値を定義します。

---

## ユーザー体験フロー
ユーザーは、長時間かかる解析処理の「待ち時間」をストレスなく過ごせるよう、適切なフィードバックを受け取ります。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (UI)
    participant Sys as システム (Backend)

    User->>UI: 解析開始を確定
    UI->>Sys: 解析ジョブのキュー投入を指示
    Sys-->>UI: ジョブID発行 (解析スタート)
    
    loop 定期的な進行状況確認
        UI->>Sys: 「いま何パーセント？」と確認
        Sys-->>UI: 現在の進捗率 (45%) と処理中のフレーム情報を返却
        UI->>User: 進捗バーを更新し、現在のアニメーションを表示
    end

    Sys->>Sys: 全フレームの解析を完了
    Sys-->>UI: ステータス完了を通知
    UI->>User: 「解析が完了しました！結果を確認してください」と表示
```

## ユーザーの期待値
- 今どれくらい進んでいるか、あとどれくらい待ちそうか（残り時間またはパーセンテージ）が常にわかること。
- 万が一解析エラー（ファイル破損等）が起きた場合、即座にその理由が通知されること。
- 解析完了時に、画面を切り替えなくても結果が利用可能になること。
