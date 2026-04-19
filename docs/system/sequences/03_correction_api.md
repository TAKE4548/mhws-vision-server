# System Sequence: データ確認 & 手動修正 (API)

本ドキュメントでは、解析結果の確認、特定ジョブでのフィルタリング、およびユーザーによる手動修正・削除の API インタラクションを定義します。

---

## API シーケンス
データの一覧取得におけるフィルタリングと、誤検知データの削除フローを追記しました。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    participant FE as Vision Client
    participant BE as Vision Server (FastAPI)
    participant DB as SQLite

    Note over FE,BE: 0. 修正用マスタデータの取得 (初回または起動時)
    FE->>BE: GET /api/v1/config/master-data
    BE-->>FE: HTTP 200 OK (スキル名リスト・レア度範囲等)

    Note over FE,BE: 1. 解析済みデータの一覧取得 (Jobフィルタリング)
    FE->>BE: GET /api/v1/talismans?job_id=uuid-...
    BE->>DB: 指定された job_id に紐づく Talismanレコードを検索
    DB-->>BE: List[TalismanModel]
    BE-->>FE: HTTP 200 OK
    Note left of BE: Response: 各項目に confidence が含まれるようになった
    Note over FE: 確信度が低い項目をUI上で赤ハイライト表示

    Note over FE,BE: 2. 手動修正の反映
    FE->>BE: PATCH /api/v1/talismans/{capture_id}
    Note right of FE: Body: { rarity: 10, skills: [...] }
    BE->>DB: レコード更新
    BE-->>FE: HTTP 200 OK
    Note left of BE: Response: { data: { capture_id: "...", validation_status: "valid" } }

    Note over FE,BE: 3. 誤検知データの削除
    FE->>BE: DELETE /api/v1/talismans/{capture_id}
    BE->>DB: capture_id に対応するレコードを物理削除（または論理削除）
    BE-->>FE: HTTP 204 No Content
```

## OpenAPI 仕様との整合性チェック
- [x] `GET /talismans`: `job_id` クエリパラメータによる絞り込みに対応。
- [x] `DELETE /talismans/{capture_id}`: 不要なデータの削除エンドポイントを追加。

---

## 実装上の注意
- **バルク操作の検討**: 大量のデータを一括で「検証済み」にしたり、一括削除したりするニーズがある場合は、将来的に `/talismans/batch` エンドポイントの検討が必要です。
- **データ整合性**: Talismanを削除した際、関連するログやJobの統計情報（Found Count等）と整合が取れるように実装する必要があります。
- **項目別確信度の活用**:
    - `rarity_confidence`, `slots_confidence`, `skill.confidence` のそれぞれが閾値（例: 0.9）を下回っている場合、FE側で該当する入力項目を強調表示（アラート）し、ユーザーの確認を促す設計とします。
    - `/config/master-data` により、修正時の入力バリデーション（存在しないスキル名のガード等）をクライアントサイドで実施可能にします。
