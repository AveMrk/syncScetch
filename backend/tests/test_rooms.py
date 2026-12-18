"""Тесты HTTP-части: health и операции с комнатами."""

from fastapi.testclient import TestClient

from backend.main import app, room_manager
from backend.room_manager import RoomManager

client = TestClient(app)


def test_health_returns_ok():
    """Проверяет, что /health возвращает статус ok."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_room_returns_id_and_name():
    """Проверяет идентификатор, имя и ссылку на созданную комнату."""
    response = client.post("/api/rooms", json={"name": "Доска для теста"})

    assert response.status_code == 200
    body = response.json()
    assert body["room_id"]
    assert body["name"] == "Доска для теста"
    assert body["url"] == f"/room/{body['room_id']}"


def test_get_room_returns_empty_snapshot():
    """Проверяет, что в новой комнате нет элементов и пользователей."""
    room_id = client.post("/api/rooms", json={}).json()["room_id"]

    response = client.get(f"/api/rooms/{room_id}")

    assert response.status_code == 200
    assert response.json()["elements"] == []
    assert response.json()["users"] == []


def test_get_unknown_room_returns_404():
    """Проверяет, что запрос несуществующей комнаты возвращает код 404."""
    response = client.get("/api/rooms/unknown-room")

    assert response.status_code == 404


def test_list_rooms_returns_created_rooms():
    """Проверяет, что список содержит только две созданные комнаты."""
    client.post("/api/rooms", json={"name": "Первая"})
    client.post("/api/rooms", json={"name": "Вторая"})

    response = client.get("/api/rooms")

    assert response.status_code == 200
    rooms = response.json()["rooms"]
    assert len(rooms) == 2
    assert {room["name"] for room in rooms} == {"Первая", "Вторая"}


def test_room_manager_create_is_idempotent_for_an_existing_id():
    """Повторное создание с занятым ID возвращает исходную комнату."""
    rooms = RoomManager()
    original = rooms.create_room("Исходное имя", "shared-id")

    duplicate = rooms.create_room("Новое имя", "shared-id")

    assert duplicate is original
    assert duplicate.name == "Исходное имя"
    assert rooms.list_rooms() == [original]


def test_room_manager_delete_reports_missing_and_existing_room():
    """Удаление возвращает False для отсутствующей комнаты и True для созданной."""
    rooms = RoomManager()
    rooms.create_room("Комната", "room-id")

    assert rooms.delete_room("missing") is False
    assert rooms.delete_room("room-id") is True
    assert rooms.get_room("room-id") is None
    assert not rooms.list_rooms()


def test_get_deleted_room_returns_404():
    """Удалённая комната перестаёт быть доступной через HTTP API."""
    room_id = client.post("/api/rooms", json={"room_id": "to-delete"}).json()["room_id"]
    assert room_manager.delete_room(room_id) is True

    response = client.get(f"/api/rooms/{room_id}")

    assert response.status_code == 404
