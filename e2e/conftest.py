"""E2E の共通の準備。アプリの URL を受け取り、各テストの始めに API で全件を消す。"""

import json
import os
import urllib.request
from types import SimpleNamespace
from typing import Any

import pytest

APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://app-e2e:8000").rstrip("/")


def _request(method: str, path: str, body: dict | None = None) -> Any:
    """アプリの API を呼び、応答の JSON（本文が無ければ None）を返す。"""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        APP_BASE_URL + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        content = response.read()
    return json.loads(content) if content else None


def _create_task(text: str, done: bool = False) -> dict:
    """やることを登録し、done が真なら完了にして返す。"""
    task = _request("POST", "/api/tasks", {"text": text})
    if done:
        task = _request("PATCH", f"/api/tasks/{task['id']}", {"done": True})
    return task


def _clear_tasks() -> None:
    """やることを全件消す。"""
    for task in _request("GET", "/api/tasks"):
        _request("DELETE", f"/api/tasks/{task['id']}")


@pytest.fixture
def app_url() -> str:
    """画面を開く URL。"""
    return APP_BASE_URL + "/"


@pytest.fixture
def api() -> SimpleNamespace:
    """やることを全件消してから、前提を作るための API の呼び出しを渡す。"""
    _clear_tasks()
    return SimpleNamespace(create_task=_create_task, list_tasks=lambda: _request("GET", "/api/tasks"))
