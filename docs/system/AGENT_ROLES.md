# Agent Roles & AIDLC Governance

本プロジェクトにおけるエージェントの役割分担と、`.agents` ディレクトリの構成指針を定義します。

## [Role Requirement]
- **Role**: `role-agent-architect`
- **Scope**: `tmp/backend/docs/system/AGENT_ROLES.md`, `.agents/`
- **Forbidden**: ビジネス要件（Backlog）の無断変更。

---

## 1. エージェントの役割 (Roles)

### 🏗️ Backend Engineer (`role-engineer`)
- **責務**: FastAPIサーバー、DB、VLM連携ロジック、API実装。
- **メインスキル**: `task-tdd-implementation`, `task-system-design`
- **主要参照**: `backend/docs/system/DEVELOPMENT_FLOW.md`

### 🎨 UX/UI Designer (`role-ux-designer`)
- **責務**: Reactコンポーネント、Tailwindスタイリング、Canvasインタラクション。
- **メインスキル**: `task-ux-design`, `task-browser-debug`
- **主要参照**: `frontend/docs/ui/MAIN_FLOW.md`

### 🛡️ Agent Architect (`role-agent-architect`)
- **責務**: エージェント間のルール（Governance）遵守、スキルの最適化。
- **メインスキル**: `role-agent-architect`

---

## 2. AIDLC ガードレール

### コンテキスト・ブロッキング
エージェントは一度に「1つのレポ、1つの関心事」に集中させます。
- **RULE**: フロントエンドのタスクを実行する際は、バックエンドのソースコードをコンテキストに含めない。
- **RULE**: APIコントラクト（`API_CONTRACT.md`）のみが、両者の唯一の共有情報とする。

### 自動検証の義務化 (Auto-Audit)
- エージェントは各ターンの終わりに、自身が書いたコードが設計ドキュメントの [Forbidden] 事項に抵触していないか自己監査を行う。

---

## 3. .agents 構成イメージ
開発開始時に、以下の構成を持った `.agents` ディレクトリを各環境に展開します。
- `.agents/skills/`: ロールごとの特化インストラクション。
- `.agents/rules/`: プロジェクト固有の規約（DDS/Walkthroughの手順など）。
