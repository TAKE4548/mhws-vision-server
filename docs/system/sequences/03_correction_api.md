# System Sequence: データ確認 & 手動修正 (API)

本ドキュメントでは、解析結果の取得から、ユーザーによる手動修正の反映に伴う API 通信を定義します。

---

## API シーケンス
本フローでは、データの一覧取得とパッチ更新の整合性を確認します。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (FastAPI)
    participant DB as SQLite

    Note over FE,BE: 1. 解析済みデータの一覧取得
    FE->>BE: GET /api/v1/talismans
    BE->>DB: Talismanレコード全件 (またはJob絞り込み) 取得
    DB-->>BE: List[TalismanModel]
    BE-->>FE: HTTP 200 OK
    Note left of BE: Response: { data: [ { capture_id: "...", skills: [...] }, ... ] }

    Note over FE,BE: 2. 手動修正の反映
    FE->>BE: PATCH /api/v1/talismans/{capture_id}
    Note right of FE: Body: { rarity: 10, skills: [...] }
    BE->>DB: capture_id をキーにレコードを特定
    BE->>DB: 指定されたフィールドのみ更新 (partial update)
    DB-->>BE: 更新後のレコード
    BE-->>FE: HTTP 200 OK
    Note left of BE: Response: { data: { capture_id: "...", validation_status: "valid" } }
```

## OpenAPI 仕様との整合性チェック
- [x] `GET /talismans`: `CommonResponse[List[TalismanOut]]` 型を返す仕様と一致。
- [x] `PATCH /talismans/{capture_id}`: `TalismanUpdate` (Optional項目のみ) を受け取り、更新後のデータを返す仕様と一致。
- [ ] 懸念事項: 特になし。`capture_id` がパスパラメータとして正しく機能することを確認済み。
