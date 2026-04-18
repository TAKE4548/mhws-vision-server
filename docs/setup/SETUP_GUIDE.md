# Backend Setup Guide: FastAPI & Vision Service

本ドキュメントは、バックエンド環境を初回構築するエージェント向けのセットアップ手順です。

## [Role Requirement]
- **Role**: `role-engineer`
- **Scope**: `tmp/backend/`
- **Forbidden**: 既存の `src/vision` へのシンボリックリンク作成（コピーまたは絶対パス参照を使用すること）。

---

## 1. 使用技術スタック
- **Language**: Python 3.12+
- **Framework**: FastAPI, Uvicorn
- **Validation**: Pydantic v2
- **Utilities**: PyYAML, python-multipart

---

## 2. セットアップ手順

### Step 1: 仮想環境の作成と有効化
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 2: 依存関係のインストール
提供されている `requirements.txt` を使用して、必要なパッケージをインストールしてください。
```powershell
pip install -r requirements.txt
```
主要な依存関係:
- `fastapi`, `uvicorn`, `pydantic`, `pyyaml`
- `paddleocr`, `opencv-python` (Visionコア)

### Step 3: プロジェクト構造の初期化
`src/` 配下に `__init__.py` を配置し、`main.py` を作成して FastAPI の基本インスタンスを立ち上げてください。

---

## 3. 動作確認
以下のコマンドでサーバーを起動し、`http://127.0.0.1:8000/docs` にアクセスできることを確認してください。
```powershell
uvicorn src.api.main:app --reload
```

## 4. [Forbidden] 事項
- エージェントは環境構築中、ホストシステムの `pip` グローバル環境を汚染しないこと（必ず venv 内で実行すること）。
- 設定ファイル `config.yaml` を作成する際、機密情報（APIキー等）をハードコードしないこと。
