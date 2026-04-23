# PBI-018: OpenAPI 3.1.0 スキーマとの再同期および ROI 座標定義の一本化

## 1. 目的
`openapi.yaml` との同期に加え、従来の YAML ベースの ROI 設定 (`TalismanConfig`) を廃止し、キャリブレーション UI 出力の `ROIProfile` をエンジンが直接使用する唯一の座標定義とする。これにより、実装を簡素化し、設定のドリフトを完全に排除する。

## 2. 変更内容

### 2.1 設定スキーマの刷新
- **`src/data/config_schema.py`**:
    - `TalismanConfig` から `parent_roi`, `grid_config`, `rarity`, `slot_grid` 等の座標関連フィールドを削除。
    - `engine` および `analysis` 設定のみを保持するよう整理。
- **`src/core/schemas.py`**:
    - `AnalysisStartRequest` に `custom_roi` を追加。
    - `ROIProfile` を最新仕様に更新。

### 2.2 解析フローの ROIProfile 必須化
- `start_analysis` エンドポイントおよび `run_analysis_task` は、解析時に必ず `ROIProfile` (保存済みまたはカスタム) を取得・保持するように変更。

### 2.3 Visionエンジンのリファクタリング (Clean Break)
- **エクストラクタの刷新**:
    - `SkillExtractor`, `SlotExtractor`, `RarityExtractor` 内の「旧グリッド計算ロジック」を全て削除。
    - `ROIProfile` の座標のみを参照して画像を切り出すよう書き換え。
- **座標変換の集約**:
    - `RelativeRect` から絶対座標への変換をベースクラスまたはユーティリティに集約。

## 3. 影響範囲
- **既存の `config.yaml`**: 座標設定が無視されるようになる（設定ファイルから削除推奨）。
- **デバッグ実行**: エンジン単体テスト時も `ROIProfile` のダミーデータが必要となる。

## 4. トレードオフ・留意事項
- **破壊的変更**: 旧設定に依存した解析は動作しなくなるが、現在有効な保存プロファイルが存在しないため、移行の最適タイミングと判断。
