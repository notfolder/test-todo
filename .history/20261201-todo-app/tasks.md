# tasks.md: やること管理アプリ（Todo）新規開発

入力: `docs/requirements.md`、`docs/detail_design.md`、`.history/20261201-todo-app/design_decisions.md`（新規フロー）

isdd-build はこの表を上から順に実行する。各タスクの検証の手順はプロジェクトルート（`/workspace/test-todo`）で実行する。

## 実装開始前

### 0. isdd-setup 導入確認

- 内容: `scripts/isdd/check.sh` が無ければ `isdd-setup` を作業フォルダで実行する。渡す値は、実行形態「コンテナ（docker compose）」、認証「無し」、外部連携「無し」、対応表の粒度 `class`、`--src src`、`--tests e2e`（詳細設計書 第 1・6・7 章）。依存の規則は「無い」（第 7 章 7-3）ので、`scripts/isdd/dependencies.json` は規則なしのままにする
- 実装する設計 ID: なし
- 完了条件: `bash scripts/isdd/check.sh` が実行でき、`scripts/isdd/completeness.json` の実行形態・認証・外部連携が詳細設計書と一致している
- 検証: `bash scripts/isdd/check.sh` を実行し、`scripts/isdd/completeness.json` を開いて 3 項目を見る

## 実装

### 1. 起動の土台（Dockerfile・依存・compose）

- 内容: `requirements.txt`（fastapi 0.165.0、uvicorn 0.55.0）、2 段の `Dockerfile`（段 `app`・段 `test`）、`compose.yaml`（`app`・`unit`・`app-e2e`・`e2e`、名前付きボリューム `todo-data`）を詳細設計書 9-1 のとおりに作る。`app` だけに `ports: "8000:8000"` と `restart: unless-stopped` を付ける
- 実装する設計 ID: `DS-OP-COMPOSE-STARTUP`、`DS-OP-SETTINGS`、`DS-OP-TEST-PROFILES`
- 完了条件: `docker compose config` がエラーなく通り、通常の起動で動くサービスが `app` だけである
- 検証: `docker compose config --services`（`app` だけが出る）、`docker compose --profile test --profile e2e config --services`（4 つ出る）

### 2. データクラス（schemas.py）

- 内容: `src/todo_app/schemas.py` に TaskCreate（前後の空白を取り除いてから 1〜100 文字を確かめる）、TaskUpdate（`done` の真偽値）、TaskOut（`id`・`text`・`done`）を作る。`src/todo_app/` に `__init__.py` は置かない
- 実装する設計 ID: `DS-MD-SCHEMAS`、`DS-SC-TASK-CREATE-REQUEST`、`DS-SC-TASK-UPDATE-REQUEST`、`DS-SC-TASK-RESPONSE`
- 完了条件: 単体テスト（空・空白だけ・101 文字の拒否、前後の空白の除去、100 文字の受け入れ）が通る
- 検証: `docker compose --profile test run --rm --build unit`

### 3. DB の読み書き（repository.py）

- 内容: `src/todo_app/repository.py` に TaskRepository を作る。`init_schema`（フォルダとテーブル `tasks` を無ければ作る）、`list_all`（`created_at` の新しい順、同じなら `id` の大きい順）、`add`、`set_done`、`delete`。テーブルは詳細設計書 3-1 のカラムと CHECK 制約のとおり。接続は操作ごとに開いて閉じ、SQL の値はプレースホルダで渡す
- 実装する設計 ID: `DS-MD-REPOSITORY`、`DS-CL-TASK-REPOSITORY`、`DS-FN-TASK-REPOSITORY-INIT-SCHEMA`、`DS-FN-TASK-REPOSITORY-LIST-ALL`、`DS-FN-TASK-REPOSITORY-ADD`、`DS-FN-TASK-REPOSITORY-SET-DONE`、`DS-FN-TASK-REPOSITORY-DELETE`、`DS-SC-TASK`
- 完了条件: 単体テスト（追加した行が未完了で返る、並び順、同じ状態の再設定が成功する、無い行の `set_done` と `delete` が「無い」を返す、同じ文の重複を許す）が通る
- 検証: `docker compose --profile test run --rm --build unit`

### 4. API と起動時の初期化（main.py）

- 内容: `src/todo_app/main.py` にモジュールの直下で FastAPI のアプリを作り、起動時に `TODO_DB_PATH`（既定 `/data/todo.db`）の TaskRepository で `init_schema` を呼ぶ。`list_tasks`（GET `/api/tasks`）、`create_task`（POST、201）、`update_task`（PATCH `/api/tasks/{id}`、無ければ 404）、`delete_task`（DELETE、204、無ければ 404）を登録し、最後に `/` へ `static` を HTML 付きで配信する
- 実装する設計 ID: `DS-MD-MAIN`、`DS-IF-LIST-TASKS-API`、`DS-IF-CREATE-TASK-API`、`DS-IF-UPDATE-TASK-API`、`DS-IF-DELETE-TASK-API`、`DS-OP-DB-INIT`
- 完了条件: 結合テスト（詳細設計書 4-1 のインターフェース仕様の正常・異常の応答、登録 → 一覧 → 切り替え → 削除の流れ）が通る
- 検証: `docker compose --profile test run --rm --build unit`

### 5. 画面（index.html・style.css・app.js）

- 内容: `src/todo_app/static/` に、詳細設計書 4-1 の画面イメージと「要件定義書に無い実装上の詳細」の表のとおりに画面を作る。`app.js` に `loadTasks`、`renderTaskList`、`submitNewTask`、`toggleTask`、`deleteTask`、`showSaveError` を置き、API の呼び出し（10 秒で打ち切り、成功以外を失敗にそろえる）は内部関数 1 つにまとめる。画面は API の成功の応答を受けてから変える。文は `textContent` で入れる。`style.css` は先頭の変数に色・角の丸み・動きの長さをまとめ、「ふわっと現れる」「弾む」「ふわっと消える」の 3 つのキーフレームを置く
- 実装する設計 ID: `DS-MD-APP-JS`、`DS-IF-TASK-LIST-SCREEN`、`DS-FN-LOAD-TASKS`、`DS-FN-RENDER-TASK-LIST`、`DS-FN-SUBMIT-NEW-TASK`、`DS-FN-TOGGLE-TASK`、`DS-FN-DELETE-TASK`、`DS-FN-SHOW-SAVE-ERROR`
- 完了条件: `docker compose up -d --build` のあと `http://localhost:8000/` で画面が開き、登録・切り替え・削除が画面でできる（詳細は E2E のタスク 7 で確かめる）
- 検証: `docker compose up -d --build` のあと `curl -fsS http://localhost:8000/` と `curl -fsS http://localhost:8000/api/tasks`

### 6. E2E のテスト環境

- 内容: `e2e/Dockerfile`（`mcr.microsoft.com/playwright/python:v1.65.2-noble` に playwright 1.65.2・pytest-playwright 0.10.0）、`e2e/requirements.txt`、`e2e/conftest.py`（`APP_BASE_URL` の受け取り、各テストの始めに API で全件を消して前提を作る共通の準備）を作る。`.gitignore` に `e2e/results/` が無ければ足す
- 実装する設計 ID: `DS-OP-TEST-PROFILES`
- 完了条件: E2E の実行コマンドでテストが 0 件でも起動から終了まで通る（`app-e2e` の healthcheck が通る）
- 検証: `docker compose --profile e2e up --build --force-recreate --abort-on-container-exit --exit-code-from e2e app-e2e e2e`

### 7. E2E のシナリオ

- 内容: 詳細設計書 8-2 の 7 つのシナリオを `e2e/` のテスト関数として書く。保存の失敗は Playwright の通信の差し替えで `/api/` への要求を通信の失敗にする。「別のブラウザ」は保存領域を共有しない新しいブラウザのプロセスで開く。見た目・動きは計算後のスタイル（背景色、`border-radius`、`animation-name`）で、速さは操作から反映までの時間で確かめる
- 実装する設計 ID: `DS-TS-ADD-AND-LIST-E2E`、`DS-TS-EMPTY-INPUT-REJECTED-E2E`、`DS-TS-TOGGLE-DONE-E2E`、`DS-TS-DELETE-E2E`、`DS-TS-PERSISTENCE-E2E`、`DS-TS-SAVE-FAILURE-E2E`、`DS-TS-LOOK-AND-SPEED-E2E`
- 完了条件: 7 つのシナリオがすべて通り、`e2e/results/e2e.xml` が出る
- 検証: `docker compose --profile e2e up --build --force-recreate --abort-on-container-exit --exit-code-from e2e app-e2e e2e`

### 8. 公開

- 内容: `app` を起動したまま、`applab app add todo 8000` でこの環境の 8000 番を公開アプリ「todo」として登録する（要件の運用「自分だけの URL で公開」による持ち主の依頼）。開ける人を増やす操作はしない。既に同じ名前で登録済みなら登録し直さない
- 実装する設計 ID: `DS-OP-PRIVATE-PUBLISH`
- 完了条件: 登録の結果に URL が出る。詳細設計書 8-5 の公開と利用者の 2 行の確認方法を実装後レビューで行い、エージェントが確かめられたものだけ「確認済み」と日付を書き、ブラウザを開くなど持ち主にしかできない確認は「未確認」のまま持ち主に示す
- 検証: `applab app list`（このアプリが持ち主だけで登録されている）

### 9. 障害対応の手順

- 内容: 詳細設計書 第 10 章の障害対応（ログの見方、起こし直し、ディスク不足の片づけ）を README.md の運用の節に書く
- 実装する設計 ID: `DS-OP-FAILURE-RECOVERY`
- 完了条件: README.md の手順のとおりに `docker compose up -d app` で起こし直したあと、登録済みのやることが残っている
- 検証: E2E とは別に `app` に 1 件登録し、`docker compose up -d --force-recreate app` のあと `curl -fsS http://localhost:8000/api/tasks` に残っている。確かめた 1 件は削除の API で消す

## 実装完了確認

### 10. 対応表（docs/trace_map.md）更新

- 内容: 実装したファイル・クラス・設計書にある `DS-FN`・`DS-IF`・`DS-SC`（データクラス）と、E2E のテスト関数（`DS-TS`）を `docs/trace_map.md` に登録する（粒度 `class`）。HTML・CSS・compose などは載せない
- 完了条件: `bash scripts/isdd/check.sh --strict` がエラー 0 件・警告 0 件で通る
- 検証: `bash scripts/isdd/check.sh --strict`

### 11. 起動確認

- 内容: 実行形態がコンテナなので、`compose.yaml` があり、`docker compose up -d --build` で全サービス（通常の起動では `app`）が起動することを確かめる
- 完了条件: 起動がエラーなく完了し、`docker compose ps` で `app` が動いている
- 検証: `docker compose up -d --build && docker compose ps`

### 12. 単体テスト・結合テスト全件通過

- 内容: 詳細設計書 8-1 の実行コマンドで全件を実行する
- 完了条件: FAIL が 0 件。失敗したら修正と再実行を繰り返す
- 検証: `docker compose --profile test run --rm --build unit`

### 13. E2E テスト全件通過

- 内容: `e2e/` のテストを全件実行する（外部連携が無いのでモードは無い）。8-2 の各 `DS-TS-*` を対応表の `DS-TS` の行でテスト関数に結ぶ
- 完了条件: FAIL が 0 件。失敗したら修正と再実行を繰り返し、全件通過まで続ける
- 検証: `docker compose --profile e2e up --build --force-recreate --abort-on-container-exit --exit-code-from e2e app-e2e e2e`

### 14. README.md 記載

- 内容: README.md に「起動方法」（`docker compose up -d --build`、公開の `applab app add todo 8000`）、画面の操作、テストの実行コマンドを書く。認証が無いので初期ユーザーの節は無い
- 完了条件: README.md を読むだけで初回起動と画面を開くところまでできる
- 検証: README.md の手順を上から読み、書いてあるコマンドがタスク 11〜13 で使ったものと一致することを見る

### 15. 実装完了チェック

- 内容: すべての設計要素を実装したかを確かめる
- 完了条件: 全項目が OK
- 検証: `python3 scripts/isdd/implementation_completeness_checker.py .`
