# TASK-REQ-033-01: セキュリティ強化と CORS ポリシーの実装

## 1. ターゲット識別
- **対象ファイル**: 
    - `src/core/config.py`
    - `src/api/main.py`
    - `src/api/v1/endpoints/analyze.py`
- **対象シンボル**: Settings, app.add_middleware, debug_start
- **行番号目安**: 
    - `config.py`: 全体
    - `main.py`: CORS設定箇所
    - `analyze.py`: `debug_start` 関数

## 2. 密閉コンテキスト (Hermetic Context)

### 2.1 必須の型定義 (src/core/config.py)
```python
class Settings(BaseSettings):
    # Server Settings
    PROJECT_NAME: str = "MHWs-Vision-Server"
    API_V1_STR: str = "/api/v1"
    API_BASE_URL: str = "http://127.0.0.1:8000"
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "src" / "data"
    DB_PATH: Path = BASE_DIR / "talisman_vision.db"
    
    # ... (省略)
```

### 2.2 既存の対象コード (src/api/main.py)
```python
# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 2.3 既存の対象コード (src/api/v1/endpoints/analyze.py)
```python
@router.post("/debug_start", include_in_schema=False)
async def debug_start(
    path: str,
    job_id: str = None
):
    """
    DEBUG ONLY: Start analysis from a local file path.
    Used for development/testing without uploading files.
    """
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    
    vision_service = get_vision_service()
    # job_id が指定されていない場合は新規作成
    if not job_id:
        import uuid
        job_id = str(uuid.uuid4())
    
    # 非同期実行
    import asyncio
    asyncio.create_task(vision_service.analyze_video(path, job_id))
    
    return {"job_id": job_id, "status": "processing", "path": path}
```

## 3. 実装要件 (Implementation Logic)
- [ ] **src/core/config.py**:
    - `DEBUG: bool = Field(default=False, env="DEBUG")` を追加。
    - `CORS_ALLOWED_ORIGINS: list[str] = Field(default_factory=lambda: ["http://localhost:3000"], env="CORS_ALLOWED_ORIGINS")` を追加。
    - `pydantic` の `Field` をインポートすること。
- [ ] **src/api/main.py**:
    - `allow_origins=["*"]` を `allow_origins=settings.CORS_ALLOWED_ORIGINS` に変更。
- [ ] **src/api/v1/endpoints/analyze.py**:
    - `from pathlib import Path` を追加。
    - `debug_start` エンドポイントを `settings.DEBUG` が `True` の場合のみ有効にする（`False` の場合は `HTTPException(404)` を投げる）。
    - `path` のバリデーションを追加：
        - `Path(path).resolve()` を使用し、解決後のパスが `settings.BASE_DIR / "debug_outputs"` 配下にあることを確認する。
        - 解決後のパスが存在しない場合は `404`、ディレクトリ外の場合は `400` を返す。
        - テスト用トラバーサルパス例: `../../secrets.txt`

## 4. 検証手順 (AC)
- [ ] `pytest tests/test_security.py` (新規作成して CORS とパスバリデーションをテスト)
- [ ] `curl -X POST "http://localhost:8000/api/v1/analyze/debug_start?path=../../secrets.txt"` がエラーになることを確認。
