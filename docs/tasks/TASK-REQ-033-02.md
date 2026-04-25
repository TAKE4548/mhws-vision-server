# TASK-REQ-033-02: 環境依存情報の排除（ドキュメント修正）

## 1. ターゲット識別
- **対象ファイル**: 
    - `docs/backend/DEVELOPMENT.md`
- **対象シンボル**: DATABASE_URL
- **行番号目安**: 20行目付近

## 2. 密閉コンテキスト (Hermetic Context)

### 2.1 既存の対象コード (docs/backend/DEVELOPMENT.md)
```ini
PROJECT_NAME="MHWs-Vision-Server"
DATABASE_URL="sqlite+aiosqlite:///./mhws_vision.db"
API_V1_STR="/api/v1"
```
※既に相対パスになっているが、他にも絶対パスが含まれていないか再点検すること。

## 3. 実装要件 (Implementation Logic)
- [ ] `docs/backend/DEVELOPMENT.md` 内に絶対パス（`C:/Users/...`等）が含まれていないか全走査し、相対パスまたはプレースホルダに修正する。
- [ ] プロジェクト全体（`docs/` 配下）に対して `C:/Users` 等の文字列を検索し、修正が必要な箇所があれば対応する。

## 4. 検証手順 (AC)
- [ ] `findstr /s "C:/" docs\*` を実行し、ヒットがないことを確認。
