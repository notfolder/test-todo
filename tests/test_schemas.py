"""入力のデータクラスの単体テスト。"""

import pytest
from pydantic import ValidationError

from todo_app.schemas import TaskCreate, TaskOut, TaskUpdate


def test_task_create_strips_whitespace() -> None:
    assert TaskCreate(text="  卵を買う  ").text == "卵を買う"


def test_task_create_accepts_100_chars() -> None:
    assert TaskCreate(text="あ" * 100).text == "あ" * 100


def test_task_create_accepts_100_chars_after_strip() -> None:
    assert TaskCreate(text=" " + "a" * 100 + " ").text == "a" * 100


@pytest.mark.parametrize("text", ["", "   ", "\t\n", "あ" * 101])
def test_task_create_rejects_invalid_text(text: str) -> None:
    with pytest.raises(ValidationError):
        TaskCreate(text=text)


@pytest.mark.parametrize("text", [1, None, ["a"]])
def test_task_create_rejects_non_string(text: object) -> None:
    with pytest.raises(ValidationError):
        TaskCreate(text=text)


def test_task_update_accepts_bool() -> None:
    assert TaskUpdate(done=True).done is True
    assert TaskUpdate(done=False).done is False


@pytest.mark.parametrize("done", ["true", 1, None, "yes"])
def test_task_update_rejects_non_bool(done: object) -> None:
    with pytest.raises(ValidationError):
        TaskUpdate(done=done)


def test_task_out_fields() -> None:
    out = TaskOut(id=1, text="牛乳を買う", done=False)
    assert out.model_dump() == {"id": 1, "text": "牛乳を買う", "done": False}
