"""TaskRepository の単体テスト。"""

import sqlite3
from pathlib import Path

import pytest

from todo_app.repository import TaskRepository


def test_init_schema_creates_folder_and_table(tmp_path: Path) -> None:
    db_path = tmp_path / "a" / "b" / "todo.db"
    repository = TaskRepository(str(db_path))
    repository.init_schema()
    repository.init_schema()
    assert db_path.exists()
    assert repository.list_all() == []
    connection = sqlite3.connect(db_path)
    assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    connection.close()


def test_add_returns_open_task(repo: TaskRepository) -> None:
    task = repo.add("牛乳を買う")
    assert task == {"id": task["id"], "text": "牛乳を買う", "done": False}


def test_list_all_newest_first(repo: TaskRepository) -> None:
    first = repo.add("牛乳を買う")
    second = repo.add("電気代を払う")
    third = repo.add("牛乳を買う")
    ids = [task["id"] for task in repo.list_all()]
    assert ids == [third["id"], second["id"], first["id"]]


def test_list_all_same_created_at_orders_by_id(repo: TaskRepository) -> None:
    connection = sqlite3.connect(repo.db_path)
    with connection:
        connection.execute(
            "INSERT INTO tasks (text, done, created_at) VALUES ('a', 0, 'X'), ('b', 0, 'X')"
        )
    connection.close()
    assert [task["text"] for task in repo.list_all()] == ["b", "a"]


def test_duplicate_text_allowed(repo: TaskRepository) -> None:
    repo.add("同じ")
    repo.add("同じ")
    assert [task["text"] for task in repo.list_all()] == ["同じ", "同じ"]


def test_set_done_toggles_and_same_state_succeeds(repo: TaskRepository) -> None:
    task = repo.add("牛乳を買う")
    assert repo.set_done(task["id"], True) == {**task, "done": True}
    assert repo.set_done(task["id"], True) == {**task, "done": True}
    assert repo.set_done(task["id"], False) == {**task, "done": False}
    assert repo.list_all()[0]["done"] is False


def test_set_done_missing_returns_none(repo: TaskRepository) -> None:
    assert repo.set_done(999, True) is None


def test_delete(repo: TaskRepository) -> None:
    task = repo.add("牛乳を買う")
    assert repo.delete(task["id"]) is True
    assert repo.list_all() == []


def test_delete_missing_returns_false(repo: TaskRepository) -> None:
    assert repo.delete(999) is False


@pytest.mark.parametrize("text", ["", "あ" * 101])
def test_table_check_rejects_invalid_text(repo: TaskRepository, text: str) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        repo.add(text)
