# Design Document: REQ-019 解析済み護石のキャプチャ画像永続化と配信パスの適正化

## 目的
バックエンドの画像保存パスの不整合を解消し、DBスキーマを拡張して画像URLを永続化することで、フロントエンド側での画像表示を安定させる。

## 現状の課題
- 画像の保存先が `src/assets/crops` になっているが、APIサーバーは `assets/crops` を配信している。
- `TalismanModel` に `image_url` が存在せず、APIレスポンス時に動的に生成している。
- そのため、サーバーのホスト名やプロトコルが変更されるとURLが壊れる可能性があり、永続的な画像管理ができていない。

## 設計詳細

### 1. 永続化ストレージ
- プロジェクトルートの `assets/crops` ディレクトリを使用する。
- 既存の `src/api/main.py` にてこのパスが `/assets/crops` としてマウントされていることを利用する。

### 2. データベース拡張
- `talismans` テーブルに `image_url` (VARCHAR) を追加。
- 解析完了時に、サーバーのベースURLを含む絶対URLを保存する。

### 3. API変更
- `list_talismans` (GET /talismans): DBの `image_url` をそのまま返却。
- `update_talisman` (PATCH /talismans/{id}): 同様にDBの `image_url` を返却。

## 依存関係
- `src/db/database.py`: スキーマ定義
- `src/services/vision_adapter.py`: 画像生成・保存ロジック
- `src/services/task_queue.py`: 永続化実行
- `src/api/v1/endpoints/talismans.py`: レスポンスマッピング
