"""API の入力と出力のデータクラス。"""

from typing import Annotated

from pydantic import BaseModel, StrictBool, StrictStr, StringConstraints

TaskText = Annotated[
    StrictStr,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


class TaskCreate(BaseModel):
    """登録の入力。文の前後の空白を取り除いたうえで 1〜100 文字かを確かめる。"""

    text: TaskText


class TaskUpdate(BaseModel):
    """完了の切り替えの入力。done が真なら完了、偽なら未完了。"""

    done: StrictBool


class TaskOut(BaseModel):
    """API が返すやること 1 件。"""

    id: int
    text: str
    done: bool
