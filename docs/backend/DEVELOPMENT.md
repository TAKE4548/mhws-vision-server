# Backend Development Guide

本ドキュメントは、バックエンドの開発環境構築、テスト実行、およびコーディング規約について説明します。

---

## 1. 開発環境の構築

### 依存関係のインストール
プロジェクトルートで以下のコマンドを実行します。
```powershell
pip install -r requirements.txt
```

### 環境変数の設定
`.env` ファイルを作成し、必要な定数を設定します。
```ini
PROJECT_NAME="MHWs-Vision-Server"
DATABASE_URL="sqlite+aiosqlite:///./mhws_vision.db"
API_V1_STR="/api/v1"
```

## 2. サーバーの起動
開発サーバー（Uvicorn）を起動します。
```powershell
python -m src.api.main
```
起動後、`http://localhost:8000/docs` にアクセスすることで、Swagger UI を通じて API を試用できます。

### シーケンス検証 (E2E Driver)
複雑な API シーケンス（SSE受信等）を検証するために、専用のドライバスクリプトが用意されています。
```powershell
# 解析ワークフロー全体を検証
python tools/e2e_driver.py --scenario a

# キャンセル処理を検証
python tools/e2e_driver.py --scenario b
```

## 4. コーディング規約
- **Type Hinting**: 全ての関数定義において、引数と戻り値に型ヒントを記述してください。
- **Async First**: DB操作やI/O、外部サービスの呼び出しは必ず `async/await` を使用してください。
- **Logging**: `logging` モジュールを使用し、エラーや主要なステータス変更を追跡可能にしてください。

---

## 5. ドキュメントの更新
APIのインターフェースに変更を加えた場合は、必ず以下のドキュメントを更新してください。
1. `docs/system/openapi.yaml`
2. `src/core/schemas.py` (Pydanticモデル)
