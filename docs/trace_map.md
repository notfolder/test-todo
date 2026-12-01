# 対応表（trace_map）

設計 ID（`DS-*`）とコードの対応。粒度は `class`（詳細設計書 7-3）。

| DS-ID | 修飾名 | 備考 |
|---|---|---|
| `DS-MD-MAIN` | `src/todo_app/main.py` | FastAPI のアプリ、API、静的ファイルの配信 |
| `DS-IF-LIST-TASKS-API` | `src/todo_app/main.py::list_tasks` | GET /api/tasks |
| `DS-IF-CREATE-TASK-API` | `src/todo_app/main.py::create_task` | POST /api/tasks |
| `DS-IF-UPDATE-TASK-API` | `src/todo_app/main.py::update_task` | PATCH /api/tasks/{id} |
| `DS-IF-DELETE-TASK-API` | `src/todo_app/main.py::delete_task` | DELETE /api/tasks/{id} |
| `DS-MD-SCHEMAS` | `src/todo_app/schemas.py` | API の入出力のデータクラス |
| `DS-SC-TASK-CREATE-REQUEST` | `src/todo_app/schemas.py::TaskCreate` | 登録の入力 |
| `DS-SC-TASK-UPDATE-REQUEST` | `src/todo_app/schemas.py::TaskUpdate` | 完了の切り替えの入力 |
| `DS-SC-TASK-RESPONSE` | `src/todo_app/schemas.py::TaskOut` | API の出力 |
| `DS-MD-REPOSITORY` | `src/todo_app/repository.py` | SQLite への読み書き |
| `DS-CL-TASK-REPOSITORY` | `src/todo_app/repository.py::TaskRepository` | クラス |
| `DS-FN-TASK-REPOSITORY-INIT-SCHEMA` | `src/todo_app/repository.py::TaskRepository.init_schema` | メソッド |
| `DS-FN-TASK-REPOSITORY-LIST-ALL` | `src/todo_app/repository.py::TaskRepository.list_all` | メソッド |
| `DS-FN-TASK-REPOSITORY-ADD` | `src/todo_app/repository.py::TaskRepository.add` | メソッド |
| `DS-FN-TASK-REPOSITORY-SET-DONE` | `src/todo_app/repository.py::TaskRepository.set_done` | メソッド |
| `DS-FN-TASK-REPOSITORY-DELETE` | `src/todo_app/repository.py::TaskRepository.delete` | メソッド |
| `DS-MD-APP-JS` | `src/todo_app/static/app.js` | 画面の操作と API の呼び出し |
| `DS-FN-LOAD-TASKS` | `src/todo_app/static/app.js::loadTasks` | 関数 |
| `DS-FN-RENDER-TASK-LIST` | `src/todo_app/static/app.js::renderTaskList` | 関数 |
| `DS-FN-SUBMIT-NEW-TASK` | `src/todo_app/static/app.js::submitNewTask` | 関数 |
| `DS-FN-TOGGLE-TASK` | `src/todo_app/static/app.js::toggleTask` | 関数 |
| `DS-FN-DELETE-TASK` | `src/todo_app/static/app.js::deleteTask` | 関数 |
| `DS-FN-SHOW-SAVE-ERROR` | `src/todo_app/static/app.js::showSaveError` | 関数 |
| `DS-TS-ADD-AND-LIST-E2E` | `e2e/test_todo_screen.py::test_add_and_list` | E2E |
| `DS-TS-EMPTY-INPUT-REJECTED-E2E` | `e2e/test_todo_screen.py::test_empty_input_rejected` | E2E |
| `DS-TS-TOGGLE-DONE-E2E` | `e2e/test_todo_screen.py::test_toggle_done` | E2E |
| `DS-TS-DELETE-E2E` | `e2e/test_todo_screen.py::test_delete` | E2E |
| `DS-TS-PERSISTENCE-E2E` | `e2e/test_todo_screen.py::test_persistence` | E2E |
| `DS-TS-SAVE-FAILURE-E2E` | `e2e/test_todo_screen.py::test_save_failure` | E2E |
| `DS-TS-LOOK-AND-SPEED-E2E` | `e2e/test_todo_screen.py::test_look_and_speed` | E2E |
