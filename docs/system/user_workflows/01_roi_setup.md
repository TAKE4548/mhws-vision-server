# User Workflow: 階層型ROIキャリブレーション

本ドキュメントでは、護石情報の認識精度を最適化するための、階層的なROI（関心領域）キャリブレーション手順を定義します。

---

## ユーザー体験フロー
キャリブレーションは、認識精度が低下した場合や、録画環境（解像度・アスペクト比）が変更された際に行う詳細設定イベントです。

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'lineColor': '#BBBBBB', 'signalColor': '#BBBBBB', 'signalTextColor': '#BBBBBB', 'labelBoxBkgColor': '#333333', 'labelBoxBorderColor': '#BBBBBB', 'labelTextColor': '#BBBBBB', 'loopTextColor': '#BBBBBB', 'noteBkgColor': '#FFF5AD', 'noteTextColor': '#333333', 'actorBkg': '#EEEEEE', 'actorTextColor': '#333333', 'actorBorder': '#666666' }}}%%
sequenceDiagram
    actor User as ユーザー
    participant UI as フロントエンド (UI)
    participant Sys as システム (Backend)

    Note over User,UI: 1. キャリブレーションの開始
    User->>UI: 「ROIキャリブレーション」を開始
    UI->>User: サンプル画像を表示（前回の動画の静止画など）

    Note over User,UI: 2. 親ROI (Parent) の調整
    User->>UI: 護石情報全体のウィンドウ範囲をドラッグで指定
    UI->>User: 窓枠が確定され、拡大プレビューを表示

    Note over User,UI: 3. 子ROI (Children) の一括/個別調整
    loop 各項目の微調整 (Rarity, Slots, Skills)
        User->>UI: 各認識項目（レア度、スキル名等）の枠を調整
        UI->>User: 親ROI内での相対的な位置関係を可視化
    end

    Note over User,UI: 4. スロット正規化ポイントの調整
    User->>UI: スロット1枠目の詳細拡大表示
    User->>UI: 背景色(BG)と枠色(Frame)の基準点をピッカーで指定

    Note over User,UI: 5. 適用と保存
    User->>UI: 「この設定をプロファイルとして保存」をクリック
    UI->>Sys: 階層型構成データ (ROI Profile) を送信 (POST)
    Sys-->>UI: 保存完了、解析へ反映
```

## 各ステップの詳細説明

### 2-1. 親ROI (Parent Window)
キャプチャ画面全体に対して、護石のステータス情報が表示されている矩形領域を指定します。以降の座標はこの親ROIを基準とした相対座標として扱われます。

### 2-2. 子クロップ範囲 (Item ROIs)
親ROIを拡大した状態で、以下の項目を個別に調整します。
- **レア度**: "RARE 10" 等が表示される領域。
- **スロット**: 各スロット枠（アイコン部とレベル部）の範囲。
- **スキル**: 各スキルの名称部とレベル（ひし形）部の範囲。

### 2-3. 正規化用ポイント (Normalization Points)
スロット1段目の「レベル表示部」をさらに拡大し、以下の2点を指定します。
- **背景色**: スロットが空または非表示の際のベースカラー。
- **枠色**: スロット枠（ひし形）の線。
これにより、明度や彩度の微妙な違いによる誤認識を抑制します。

### 2-4. プロファイルの保存
設定した座標群に名前（例: "1080p Standard"）を付けて保存します。システムは解像度・アス比ごとに最適なプロファイルを自動選択、または手動選択可能にします。
