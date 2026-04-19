# API Contract (Single Source of Truth)

本ドキュメントは、MHWs Talisman Vision システムにおけるフロントエンド(FE)とバックエンド(BE)間のデータ交換フォーマットを定義する唯一の正解(SSoT)です。

---

## 1. 共通ステータス

### ValidationStatus
| 値 | 説明 |
| :--- | :--- |
| `valid` | 正常に認識され、検証済み。 |
| `needs_selection` | OCR候補が複数ある、または確信度が低くユーザー確認が必要。 |
| `error` | 認識に失敗、または致命的な矛盾がある。 |

### AnalysisJobStatus
| 値 | 説明 |
| :--- | :--- |
| `pending` | 動画アップロード完了、解析開始待ち。 |
| `processing` | 解析実行中。 |
| `completed` | 解析完了。 |
| `failed` | 解析失敗。 |

---

## 2. ROI キャリブレーション (ROI Configuration)

### ROIProfile (階層構造)
護石情報窓（Parent）を起点とした相対座標で各項目を定義します。

```typescript
interface ROIProfile {
  profile_id?: string;
  name: string;
  resolution: { width: number; height: number; };
  parent_window: Rect;
  rarity: RelativeRect;
  slots: [SlotROI, SlotROI, SlotROI];
  skills: [SkillROI, SkillROI, SkillROI];
  normalization: {
    bg_point: Point;      // 背景色抽出点 (Relative to SlotROI.level)
    frame_point: Point;   // 枠線色抽出点 (Relative to SlotROI.level)
  };
}

interface Rect { x: number; y: number; w: number; h: number; }
interface RelativeRect { x_rel: number; y_rel: number; w: number; h: number; }
interface Point { x_rel: number; y_rel: number; }

interface SlotROI {
  id: number;
  icon: RelativeRect;   // スロットカテゴリ（アイコン）
  level: RelativeRect;  // スロットレベル（ひし形）
}

interface SkillROI {
  id: number;
  name: RelativeRect;   // スキル名 OCR範囲
  level: RelativeRect;  // スキルレベル OCR範囲
}
```

---

## 3. 解析データ (Talisman Data)

### SkillInfo
```typescript
interface SkillInfo {
  name: string;
  level: number;
  confidence: number;      // OCR確信度 (0.0 - 1.0)
  lv_confidence?: number;  // レベル認識確信度
}
```

### Talisman (Result)
```typescript
interface Talisman {
  capture_id: string;
  job_id: string;
  rarity: number;
  slots: number[];         // [3, 2, 1] 等
  skills: SkillInfo[];
  confidence: number;      // 全体的な確信度
  validation_status: ValidationStatus;
}
```

---

## 4. API Endpoints (概要)
詳細は `openapi.yaml` を参照してください。

- **Analyze**: `/analyze/video` (Upload) -> `/analyze/start` (Start) -> `/analyze/status` (Polling)
- **Vision**: `/vision/preview` (ROI確認用)
- **Config**: `/config/roi/profiles` (保存/読込)
- **Data**: `/talismans` (一覧/修正/削除)
