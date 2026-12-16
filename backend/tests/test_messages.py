"""Проверка входящих WebSocket-сообщений."""

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
line = {
    "type": "line",
    "color": "#111827",
    "width": 2,
    "x1": 0,
    "y1": 0,
    "x2": 10,
    "y2": 10,
}


@pytest.mark.parametrize(
    "payload",
    [
        {"type": "ping"},
        {"type": "join", "user_id": 42},
        {"type": "join", "extra": True},
    ],
)
def test_invalid_first_message_rejected(payload):
    with client.websocket_connect("/ws/messages") as socket:
        socket.send_json(payload)
        assert socket.receive_json()["type"] == "error"
        assert socket.receive()["code"] == 1008


@pytest.mark.parametrize(
    "payload",
    [
        {"type": []},
        {"type": {}},
        {"type": "join", "name": 123},
        {"type": "draw"},
        {"type": "draw", "element": line, "from": "other"},
        {"type": "draw", "element": {**line, "width": "2"}},
        {"type": "clear", "element": line},
        {"type": "leave", "name": "other"},
        {"type": "ping", "extra": True},
    ],
)
def test_invalid_message_preserves_board_and_connection(payload):
    with client.websocket_connect("/ws/messages") as socket:
        socket.send_json({"type": "join", "user_id": "u1", "name": "Alice"})
        assert socket.receive_json()["type"] == "init"
        socket.send_json({"type": "draw", "element": line})
        socket.send_json(payload)
        assert socket.receive_json()["type"] == "error"
        socket.send_json({"type": "ping"})
        assert socket.receive_json()["type"] == "pong"
        assert len(client.get("/api/rooms/messages").json()["elements"]) == 1
