"""単体テスト・結合テストの共通の準備。"""

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from todo_app.repository import TaskRepository


@pytest.fixture
def repo(tmp_path: Path) -> TaskRepository:
    """一時フォルダの SQLite ファイルを使う TaskRepository。"""
    repository = TaskRepository(str(tmp_path / "sub" / "todo.db"))
    repository.init_schema()
    return repository


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """一時フォルダの SQLite ファイルでアプリを起動したテスト用のクライアント。"""
    monkeypatch.setenv("TODO_DB_PATH", str(tmp_path / "data" / "todo.db"))
    import todo_app.main as main

    main = importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client
