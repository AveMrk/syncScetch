"""Проверка входящих WebSocket-сообщений."""

import pytest
from fastapi.testclient import TestClient

from backend.main import app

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
    """
    Проверяет, что сервер отклоняет невалидное первое сообщение в WebSocket-сессии.

    Сценарий:
        - Клиент подключается к /ws/messages.
        - Отправляется невалидный payload.
        - Сервер должен вернуть JSON-сообщение с type="error".
        - Далее ожидается закрытие соединения с кодом 1008 (Protocol Error).

    Параметры:
        payload (dict): невалидный JSON-объект, который не соответствует
        схеме сообщений.

    Ожидаемый результат:
        - Первое полученное сообщение имеет поле "type" == "error".
        - Соединение закрывается с кодом 1008.

    Значения payload передаются через параметризацию теста и покрывают случаи:
      - неверный тип поля type (список, словарь),
      - несоответствие типов значений,
      - отсутствие обязательных полей,
      - лишние поля.
    """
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
    """
    Убеждается, что при получении невалидного сообщения сервер:
      - возвращает ошибку,
      - не разрывает соединение,
      - сохраняет состояние доски (ранее добавленные элементы не удаляются).

    Сценарий:
        1. Клиент подключается и отправляет "join" → ожидает "init".
        2. Отправляет валидное сообщение "draw" → элемент добавляется на доску.
        3. Отправляет невалидный payload → ожидает сообщение с type="error".
        4. Проверяет, что соединение живо: отправляет "ping" → получает "pong".
        5. Проверяет через API, что количество элементов на доске осталось равным 1
           (т.е. валидный элемент не был удалён из-за ошибки).

    Параметры:
        payload (dict): невалидное сообщение, нарушающее схему протокола.

    Ожидаемый результат:
        - Сообщение об ошибке (type="error") получено сразу после отправки payload.
        - WebSocket-соединение остаётся активным (подтверждается парой ping/pong).
        - Состояние доски не изменилось: в /api/rooms/messages ровно 1 элемент.

    Значения payload передаются через параметризацию и включают:
      - ошибки типов,
      - отсутствующие обязательные поля,
      - лишние/некорректные поля,
      - сообщения, не предназначенные для текущего контекста.
    """
    with client.websocket_connect("/ws/messages") as socket:
        socket.send_json({"type": "join", "user_id": "u1", "name": "Alice"})
        assert socket.receive_json()["type"] == "init"
        socket.send_json({"type": "draw", "element": line})
        socket.send_json(payload)
        assert socket.receive_json()["type"] == "error"
        socket.send_json({"type": "ping"})
        assert socket.receive_json()["type"] == "pong"
        assert len(client.get("/api/rooms/messages").json()["elements"]) == 1
