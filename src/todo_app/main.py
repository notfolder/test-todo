"""FastAPI のアプリ。やることの API と画面の静的ファイルを配る。"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.staticfiles import StaticFiles

from todo_app.repository import TaskRepository
from todo_app.schemas import TaskCreate, TaskOut, TaskUpdate

STATIC_DIR = Path(__file__).resolve().parent / "static"

repository = TaskRepository(os.environ.get("TODO_DB_PATH", "/data/todo.db"))


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """起動時に DB のフォルダとテーブルが無ければ作る。"""
    repository.init_schema()
    yield


app = FastAPI(title="やること", lifespan=_lifespan)


@app.get("/api/tasks", response_model=list[TaskOut])
def list_tasks() -> list[dict]:
    """やることを新しい順で全件返す。"""
    return repository.list_all()


@app.post("/api/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate) -> dict:
    """前後の空白を取り除いて確かめ済みの文で、やることを未完了で登録する。"""
    return repository.add(payload.text)


@app.patch("/api/tasks/{task_id}", response_model=TaskOut)
def update_task(task_id: int, payload: TaskUpdate) -> dict:
    """やることの状態（完了・未完了）を書き換える。無ければ 404 を返す。"""
    task = repository.set_done(task_id, payload.done)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    return task


@app.delete("/api/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int) -> Response:
    """やることを削除する。無ければ 404 を返す。"""
    if not repository.delete(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
