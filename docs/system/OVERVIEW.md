# System Overview (High-Level Architecture)

本ドキュメントは、MHWs Talisman Vision システム全体の高レベルな構造と設計指針を定義します。

---

## 1. システム目的
MHWs Talisman Vision は、モンスターハンターワイルズ（MHWS）の護石（タリスマン）動画から、画像認識（OCRおよびパターンマッチング）を用いてデータを自動的に抽出・デジタル化するシステムです。

## 2. システム全体構成
システムは大きく分けて以下の2つのコンポーネントで構成されます。

- **mhws-vision-client (Frontend)**: ユーザーインターフェース。動画のアップロード、ROI（解析範囲）の設定、解析結果の確認・修正を担当。
- **mhws-vision-server (Backend)**: 本リポジトリ。解析ジョブの管理、動画解析エンジン（OpenCV/PaddleOCR）、データの永続化を担当。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'edgeLabelBackground': '#333333', 'tertiaryColor': '#333333', 'mainBkg': '#EEEEEE', 'nodeBorder': '#666666', 'lineColor': '#BBBBBB', 'primaryTextColor': '#333333' }}}%%
graph LR
    User([User]) <--> Client[Vision Client / Vite]
    Client <--> API[Vision Server / FastAPI]
    subgraph "Backend Internals"
        API <--> DB[(SQLite)]
        API <--> Vision[Vision Pipeline]
        API <--> Assets[Static Assets / WebP]
    end
```

## 3. 主要な設計原則
1. **SSoT (Single Source of Truth)**: 全てのAPI仕様および型定義は `docs/system/openapi.yaml` を唯一の正解とします。
2. **非同期解析**: 重い動画解析処理はバックグラウンドで実行し、ユーザーに即座に応答を返します。
3. **人間による確認 (Human-in-the-loop)**: OCRの確信度が低いデータについては、ユーザーがUI上で確認・修正することを前提としたステータス管理を行います。

## 4. 共通リソース
- **API仕様**: [openapi.yaml](./openapi.yaml)
- **ユーザーワークフロー**: [USER_WORKFLOW.md](./USER_WORKFLOW.md)
- **バックエンド詳細仕様**: [docs/backend/ARCHITECTURE.md](../backend/ARCHITECTURE.md)

---

## 5. [Important] 開発者向けルール
- システム全体の挙動に影響を与える変更を行う場合は、まず `docs/system/` 内のドキュメント（特に OpenAPI）を更新し、フロントエンドとの合意を取ってください。
