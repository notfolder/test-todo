"""やることのテーブル（SQLite）への読み書き。"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 100),
    done INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1)),
    created_at TEXT NOT NULL
)
"""

_SELECT_COLUMNS = "SELECT id, text, done FROM tasks"


def _to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """DB の行を、id・text・done を持つ辞書にする。"""
    return {"id": row["id"], "text": row["text"], "done": bool(row["done"])}


class TaskRepository:
    """やることのテーブルへの読み書きを行う。接続は操作ごとに開いて閉じる。"""

    def __init__(self, db_path: str) -> None:
        """DB ファイルのパスを受け取る。"""
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        """DB に接続する。行は列名で読めるようにする。"""
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _run(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> tuple[list[sqlite3.Row], int]:
        """SQL を 1 文実行してコミットし、結果の行と変更した行数を返す。"""
        connection = self._connect()
        try:
            with connection:
                cursor = connection.execute(sql, params)
                rows = cursor.fetchall()
                changed = cursor.rowcount
            return rows, changed
        finally:
            connection.close()

    def init_schema(self) -> None:
        """DB ファイルの置き場所のフォルダとテーブル tasks が無ければ作る。

        読み込みが書き込みに待たされないよう、DB を WAL モードにする（設定は DB ファイルに残る）。
        """
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._run("PRAGMA journal_mode=WAL")
        self._run(_CREATE_TABLE_SQL)

    def list_all(self) -> list[dict[str, Any]]:
        """全件を登録日時の新しい順（同じなら id の大きい順）で返す。"""
        rows, _ = self._run(f"{_SELECT_COLUMNS} ORDER BY created_at DESC, id DESC")
        return [_to_dict(row) for row in rows]

    def add(self, text: str) -> dict[str, Any]:
        """文を未完了・今の日時（UTC）で 1 行追加し、追加した行を返す。"""
        created_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        rows, _ = self._run(
            "INSERT INTO tasks (text, done, created_at) VALUES (?, 0, ?) "
            "RETURNING id, text, done",
            (text, created_at),
        )
        return _to_dict(rows[0])

    def set_done(self, task_id: int, done: bool) -> dict[str, Any] | None:
        """指定の行の done を書き換え、書き換えた行を返す。行が無ければ None を返す。"""
        rows, _ = self._run(
            "UPDATE tasks SET done = ? WHERE id = ? RETURNING id, text, done",
            (1 if done else 0, task_id),
        )
        return _to_dict(rows[0]) if rows else None

    def delete(self, task_id: int) -> bool:
        """指定の行を消し、消したかどうかを返す。"""
        _, changed = self._run("DELETE FROM tasks WHERE id = ?", (task_id,))
        return changed > 0
