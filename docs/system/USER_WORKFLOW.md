# Functional Workflow: Talisman Vision

本ドキュメントでは、エンドユーザーが「護石動画からデータを自動抽出・登録する」際の一連の機能的な流れ（Main Use Workflow）を定義します。

---

## 1. ユーザー体験フロー概要

ユーザーは以下のステップで護石情報のデジタル化を行います。

```mermaid
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (Vite)
    participant BE as バックエンド (FastAPI)
    participant CV as ビジョン・エンジン

    User->>UI: 動画ファイルを選択/アップロード
    UI->>BE: 解析リクエスト (POST /analyze/video)
    BE-->>UI: Job ID 発行 (202 Accepted)
    
    loop 進捗モニタリング
        UI->>BE: ステータス確認 (GET /analyze/status/{id})
        BE-->>UI: 進捗率 (0-100%)
    end

    CV->>CV: 画像処理 & 護石データ抽出
    CV->>BE: 抽出データ保存 (SQLite)
    BE-->>UI: 解析完了通知
    
    UI->>BE: 抽出データ取得 (GET /talismans)
    BE-->>UI: 護石データ一覧

    User->>UI: 必要に応じて手動修正・確定
    UI->>BE: データの更新 (PATCH /talismans/{id})
```

---

## 2. 各ステップの詳細

### Step 1: 解析リクエストとROI設定
- **アクション**: ユーザーが録画した護石一覧動画をアップロードします。
- **ROI設定**: 
    - 解析開始前に、ユーザーはプレビューAPI（`GET /api/v1/vision/preview`）を使用して、認識範囲が正しいかを確認・調整します。
- **バックエンドの動き**: 
    - `POST /api/v1/analyze/video` で `multipart/form-data` 形式のファイルを受け取り、ジョブを生成します。
    - ファイルパス（`video_path`）は DB に保存され、プレビューAPIから参照可能になります。
    - 解析終了後に自動的にファイルは削除されます（設定調整中は保持されます）。

### Step 2: 非同期解析とプログレス表示
- **アクション**: UI上に「解析中... 45%」のように進捗が表示されます。
- **バックエンドの動き**: 
    - `TaskManager` が動画フレームを処理するごとに `progress` を更新します。
    - `InferenceEngine` (PaddleOCR + Regex) が護石のレア度、スロット、スキル名を抽出します。

### Step 3: 結果の確認と手動バリデーション
- **アクション**: 解析が終わると、抽出された護石がリスト表示されます。OCRの誤認識がある場合、ユーザーが手動で修正します。
- **バックエンドの動き**: 
    - `GET /api/v1/talismans` で現在の全データを取得します。
    - `PATCH /api/v1/talismans/{id}` で、ユーザーが行った手動入力を永続化します。

### Step 4: 最終データ管理
- **アクション**: 確定した護石データは、外部ツール（シミュレータ）への出力などに利用可能な状態で保持されます。

---

## 3. 状態遷移 (Status Design)

| 状態 (status) | 内容 | 次の遷移 |
| :--- | :--- | :--- |
| `pending` | ジョブがキューに入り、開始を待っている状態 | `processing` |
| `processing` | ビジョンエンジンが動画をフレーム単位で解析中 | `completed` / `failed` |
| `completed` | 全フレームの解析が終了し、データがDBに格納された状態 | - |
| `failed` | ファイル読み込み失敗やエラーで中断された状態 | - |

---

## 4. [Important] 実装上の注意点
- **リソース管理**: 動画解析は重いため、同時に複数の解析ジョブを走らせないようにバックエンド側で制御が必要です。
- **確信度 (Confidence)**: OCRの確信度が低いデータについては、UI側で「要確認」フラグを立ててユーザーの注意を促すことを推奨します。
