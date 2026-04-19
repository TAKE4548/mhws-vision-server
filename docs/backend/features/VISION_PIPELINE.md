# Vision Pipeline Technical Spec

本ドキュメントは、動画フレームから護石データを抽出する「ビジョン・パイプライン」の実装詳細とアルゴリズムについて定義します。

---

## 1. 処理フロー概要
`src/vision/` に実装された推論エンジンは、以下のパイプラインを通じて画像データをパースします。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'edgeLabelBackground': '#333333', 'tertiaryColor': '#333333', 'mainBkg': '#EEEEEE', 'nodeBorder': '#666666', 'lineColor': '#BBBBBB', 'primaryTextColor': '#333333' }}}%%
graph TD
    Frame[Input Frame / WebP] --> Pre[Preprocessing]
    Pre --> ROI[ROI Selection]
    ROI --> Split[Region Splitting]
    
    subgraph "Parallel Recognition"
        Split --> Rarity[Rarity Detection / Pattern Match]
        Split --> Slots[Slot Detection / Pattern Match]
        Split --> Skills[Skill OCR / PaddleOCR]
    end
    
    Rarity --> Consol[Data Consolidation]
    Slots --> Consol
    Skills --> Consol
    Consol --> Master[MasterMatcher / Regex Correction]
    Master --> Result[Final Talisman Object]
```

## 2. 各コンポーネント詳細

### ROI (Region of Interest)
- 解析対象を護石詳細ウィンドウに限定することで、OCRの誤爆を削減し、処理速度を向上させます。
- ユーザーによる座標（x, y, w, h）指定をサポートし、`GET /api/v1/vision/preview` 経由で視覚的に確認可能です。

### OCR エンジン (PaddleOCR)
- スキル名およびスキルのレベルを認識するために使用します。
- 日本語フォントに最適化されたモデルを使用し、信頼度スコア（Confidence）を出力します。

### パターンマッチング (OpenCV)
- スロット数、スロットレベル、およびレア度（アイコンの色）の特定に使用します。
- スロット画像テンプレートとのテンプレートマッチング（`TM_CCOEFF_NORMED`）を行い、閾値判定によって状態を決定します。

### マスターデータ照合 (MasterMatcher)
- OCRで読み取った文字列を、ゲーム内の正式なスキル名リストと照合します。
- 部分一致や編集距離を用いた曖昧検索を行い、補正をかけます。

---

## 3. 実装上の注意点
- **リソース管理**: PaddleOCRのモデルはメモリ消費が大きいため、`VisionService` (Adapter) 経由でシングルトンとして管理されます。
- **スレッドセーフ**: Visionエンジン自体はステートレスに設計されていますが、背後のライブラリ（OpenCV/Paddle）の制限により、呼び出し側での排他制御が推奨されます。

---

## 4. [Forbidden] 事項
- **直接アクセス**: Routing層から `src/vision` を直接インポートしないこと。必ず `src/services/vision_adapter.py` を介して呼び出してください。
