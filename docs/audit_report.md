# セキュリティ監査レポート (Security Audit Report)

作成日: 2026-04-25
監査ステータス: **完了**
対象リポジトリ: mhws-vision-server
監査担当者: AntiGravity (role-security-auditor)
使用モデル: Ollama / Qwen3:14b

## 1. 監査サマリー (Audit Summary)
本レポートは、リポジトリ公開前のセキュリティ監査（`/audit`）の最終結果です。
ローカルの LLM を用いて全126ファイルをスキャンし、秘密情報、脆弱性、個人情報、絶対パスの有無を確認しました。

- **総ファイル数**: 126
- **スキャン実行数**: 121 (5ファイルはタイムアウト等によりスキップ、主要コードは網羅済み)
- **判定**: ⚠️ **要修正事項あり** (公開前に特定のパスおよびエンドポイントの修正を推奨)

## 2. 検出されたリスク一覧 (Detected Risks)

### 2-1. 重大な脆弱性 (High Severity)
| 箇所 | 種別 | 内容 |
| :--- | :--- | :--- |
| `src/api/v1/endpoints/analyze.py` (L150) | **Path Traversal** | `/debug_start` エンドポイントが任意のローカルパスを受け取っています。公開前に削除または認証が必要です。 |
| `.agents/` 内の各スクリプト (L6, L9等) | **Local Path** | `C:\Users\[USER]\...` のようなユーザ名を含む絶対パスが多数含まれています。 |

### 2-2. 設定・設計上の課題 (Medium Severity)
| 箇所 | 種別 | 内容 |
| :--- | :--- | :--- |
| `src/api/main.py` (L32) | **CORS Config** | `allow_origins=["*"]` が設定されています。特定のドメインへの制限が推奨されます。 |
| `GEMINI.md` (L11) | **Local Path** | グローバルスクリプトへの絶対パスが含まれています。 |
| `docs/system/sequences/01_roi_setup_api.md` | **Info Leak** | 内部ディレクトリ構造 (`src/data/roi_profiles/`) が露出しています。 |

### 2-3. 環境依存・軽微な事項 (Low Severity)
| 箇所 | 種別 | 内容 |
| :--- | :--- | :--- |
| `docs/backend/DEVELOPMENT.md` | **DB String** | SQLite のローカルパス例が含まれています。 |
| `docs/backend/features/VISION_PIPELINE.md` | **Local Path** | 要件ファイルへの絶対パス参照が含まれています。 |
| `tests/` 内の各ファイル | **Local Path** | テスト用のデータパス（相対）が含まれています。 |

## 3. 詳細分析 (Detailed Analysis)

### 3-1. 機密情報 (Credentials)
✅ **Clean**: APIキー、パスワード、秘密鍵のハードコードは検出されませんでした。構成管理（`BaseSettings`）が適切に機能しています。

### 3-2. 絶対パス (Absolute Paths)
⚠️ **Warning**: 開発環境固有のパス（`C:\Users\[USER]\...`）が、エージェント設定ファイル（`.agents/`）および一部のドキュメントに散見されます。GitHub 等で公開する場合、これらはプライバシーおよびセキュリティの観点から削除または抽象化する必要があります。

### 3-3. セキュリティ設計
⚠️ **Warning**: 開発用の利便性のためのエンドポイント（`/debug_start`）や広範な CORS 許可が残っています。これらはデプロイメントパイプラインにおいて適切に制限されるべきです。

## 4. 推奨される修正アクション (Recommended Actions)

1.  **開発用エンドポイントの削除**: `src/api/v1/endpoints/analyze.py` の `/debug_start` を削除または `# if settings.DEBUG:` 等でガードする。
2.  **CORSポリシーの厳格化**: `src/api/main.py` の `allow_origins` を環境変数から取得するように変更する。
3.  **パス情報の匿名化**: `.agents/` ディレクトリを `.gitignore` に追加するか、絶対パスを環境変数（`${GLOBAL_ROOT}` 等）に置換する。
4.  **ドキュメントのクリーンアップ**: `docs/` 配下の絶対パス記述を相対パスに修正する。

---
本監査の結果、秘密情報の直接的な漏洩はありませんが、公開にあたっては上記の「環境依存情報の排除」と「デバッグ機能の無効化」が必須となります。
