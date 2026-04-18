# Feature Spec: Task Queue & Async Processing

## [Role Requirement]
- **Role**: `role-engineer`
- **Scope**: `tmp/backend/src/services/task_queue.py`
- **Forbidden**: 重い画像処理をメインのAPIスレッド（FastAPIのイベントループ）で同期実行すること。

---

## 1. 概要
長時間かかる解析処理を非同期に行い、UIの応答性を維持するためのバックグラウンド・タスク・パイプラインを実装します。

## 2. 実装指針
1. **Background Tasks**: 初期実装では FastAPI の `BackgroundTasks` を使用し、Python 内の別スレッドで実行する。
2. **Persistence**: 解析結果と進捗状況を DB またはスレッドセーフな `SessionStore` に保存する。
3. **Progress Tracking**: 解析完了率（例: 50%完了）を定期的に更新し、フロントエンドに通知できる状態にする。

---

## 3. シーケンス
1. クライアントが動画解析をリクエスト。
2. サーバーが `job_id` を生成。
3. サーバーがタスクをキューに入れ、即座に `202 Accepted` を返却。
4. バックグラウンドスレッドで解析が走り、結果がDBへ書き込まれる。
5. 解析完了後、`job_id` のステータスを `completed` に更新。

---

## 4. [Forbidden] 事項
- タスク実行中に例外が発生した場合、プロセス全体を落とさないよう確実にエラーハンドリングを行い、エラー内容を `job_id` のステータスに記録すること。
