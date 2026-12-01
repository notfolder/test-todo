"""4 つの API の結合テスト。"""

import pytest
from fastapi.testclient import TestClient


def test_list_empty(client: TestClient) -> None:
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_create_strips_and_returns_201(client: TestClient) -> None:
    response = client.post("/api/tasks", json={"text": "  卵を買う  "})
    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], "text": "卵を買う", "done": False}
    assert set(body) == {"id", "text", "done"}


def test_create_accepts_100_chars(client: TestClient) -> None:
    response = client.post("/api/tasks", json={"text": "a" * 100})
    assert response.status_code == 201


@pytest.mark.parametrize(
    "payload",
    [{"text": ""}, {"text": "   "}, {"text": "a" * 101}, {}, {"text": 123}, {"text": None}],
)
def test_create_invalid_returns_422(client: TestClient, payload: dict) -> None:
    assert client.post("/api/tasks", json=payload).status_code == 422
    assert client.get("/api/tasks").json() == []


def test_update_missing_returns_404(client: TestClient) -> None:
    assert client.patch("/api/tasks/999", json={"done": True}).status_code == 404


@pytest.mark.parametrize("payload", [{}, {"done": "true"}, {"done": 1}, {"done": None}])
def test_update_invalid_done_returns_422(client: TestClient, payload: dict) -> None:
    task = client.post("/api/tasks", json={"text": "牛乳を買う"}).json()
    assert client.patch(f"/api/tasks/{task['id']}", json=payload).status_code == 422


def test_update_non_integer_id_returns_422(client: TestClient) -> None:
    assert client.patch("/api/tasks/abc", json={"done": True}).status_code == 422


def test_delete_missing_returns_404(client: TestClient) -> None:
    assert client.delete("/api/tasks/999").status_code == 404


def test_flow_add_list_toggle_delete(client: TestClient) -> None:
    milk = client.post("/api/tasks", json={"text": "牛乳を買う"}).json()
    bill = client.post("/api/tasks", json={"text": "電気代を払う"}).json()
    milk2 = client.post("/api/tasks", json={"text": "牛乳を買う"}).json()
    listed = client.get("/api/tasks").json()
    assert [task["id"] for task in listed] == [milk2["id"], bill["id"], milk["id"]]
    assert all(task["done"] is False for task in listed)

    response = client.patch(f"/api/tasks/{bill['id']}", json={"done": True})
    assert response.status_code == 200
    assert response.json() == {**bill, "done": True}
    same = client.patch(f"/api/tasks/{bill['id']}", json={"done": True})
    assert same.status_code == 200 and same.json()["done"] is True
    back = client.patch(f"/api/tasks/{bill['id']}", json={"done": False})
    assert back.json()["done"] is False

    response = client.delete(f"/api/tasks/{bill['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert [task["id"] for task in client.get("/api/tasks").json()] == [milk2["id"], milk["id"]]
    assert client.delete(f"/api/tasks/{bill['id']}").status_code == 404


def test_root_serves_screen(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
