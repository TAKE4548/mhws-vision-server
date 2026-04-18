# Feature Spec: Vision Service Adapter

## [Role Requirement]
- **Role**: `role-engineer`
- **Scope**: `tmp/backend/src/services/vision_adapter.py`
- **Forbidden**: `src/vision/` 内のオリジナルコードの直接編集。

---

## 1. 概要
既存の強力な `InferenceEngine` を、FastAPIサービスから安全かつ効率的に呼び出すためのアダプター層を実装します。

## 2. 実装要件
1. **Singleton/Shared Instance**: 各リクエストで `InferenceEngine` を初期化せず、アプリケーション起動時に一度だけロードする。
2. **Resource Management**: GPUメモリの枯渇を防ぐため、並列実行数を制御するセマフォを導入する。
3. **Data Mapping**: `src.vision.inference_engine` が返す辞書形式を、`API_CONTRACT.md` で定義された Pydantic モデルへ正確にマッピングする。

## 3. アダプターインターフェース (イメージ)
```python
class VisionService:
    def __init__(self, engine: InferenceEngine):
        self._engine = engine
    
    async def process_frame(self, image_data: bytes) -> TalismanResult:
        ...
```

---

## 4. [Forbidden] 事項
- ビジョンエンジンの例外（VLMの接続エラー等）を握りつぶし、空のデータを返さないこと。必ずログを記録し、ステータスとして通知すること。
