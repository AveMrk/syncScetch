"""Управление WebSocket-соединениями и рассылка событий между клиентами."""

import json
import logging
import uuid
from typing import Dict, List, Optional

from fastapi import WebSocket
from pydantic import TypeAdapter, ValidationError
from websockets.exceptions import ConnectionClosed

from .models.messages import IncomingMessage
from .room_manager import RoomManager

message_adapter = TypeAdapter(IncomingMessage)

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Хранит активные соединения: room_id -> {user_id: WebSocket}."""

    def __init__(self, room_manager: RoomManager) -> None:
        self.room_manager = room_manager
        self.max_message_size = 64 * 1024
        self.connections: Dict[str, Dict[str, WebSocket]] = {}

    def register(
        self, room_id: str, user_id: str, name: str, websocket: WebSocket
    ) -> dict:
        """
        Регистрирует пользователя в комнате и устанавливает соединение через WebSocket.

        Параметры:
            room_id: идентификатор комнаты.
            user_id: идентификатор пользователя.
            name: отображаемое имя пользователя.
            websocket: экземпляр WebSocket-соединения для пользователя.

        Возвращает:
            dict: сериализованное представление участника
            (результат participant.model_dump()).
        """
        room = self.room_manager.get_or_create_room(room_id)
        self.connections.setdefault(room_id, {})[user_id] = websocket
        participant = room.add_participant(user_id, name)
        return participant.model_dump()

    def unregister(self, room_id: str, user_id: str) -> None:
        """
        Отменяет регистрацию пользователя в комнате: удаляет участника из комнаты
        и закрывает WebSocket‑соединение.

        Параметры:
            room_id: идентификатор комнаты.
            user_id: идентификатор пользователя.
        """
        room = self.room_manager.get_room(room_id)
        if room is not None:
            room.remove_participant(user_id)
        room_connections = self.connections.get(room_id)
        if room_connections is not None:
            room_connections.pop(user_id, None)
            if not room_connections:
                self.connections.pop(room_id, None)

    def users(self, room_id: str) -> List[dict]:
        """
        Возвращает список участников комнаты. Если комната не найдена — пустой список.

        Параметры:
            room_id: идентификатор комнаты.

        Возвращает:
            Список словарей с данными участников либо пустой список.
        """
        room = self.room_manager.get_room(room_id)
        return room.participants_list() if room is not None else []

    async def send(self, room_id: str, user_id: str, message: dict) -> None:
        """
        Отправляет сообщение через WebSocket указанному пользователю в комнате.
        Если соединение не найдено — ничего не делает.

        Параметры:
            room_id: идентификатор комнаты.
            user_id: идентификатор пользователя.
            message: сообщение в виде словаря (будет сериализовано в JSON).
        """
        websocket = self.connections.get(room_id, {}).get(user_id)
        if websocket is not None:
            await websocket.send_text(json.dumps(message, ensure_ascii=False))

    async def broadcast(
        self, room_id: str, message: dict, exclude_user_id: Optional[str] = None
    ) -> int:
        """Отправляет сообщение всем подключённым в комнате, кроме exclude_user_id."""
        sent = 0
        for user_id, websocket in list(self.connections.get(room_id, {}).items()):
            if user_id == exclude_user_id:
                continue
            try:
                await websocket.send_text(json.dumps(message, ensure_ascii=False))
                sent += 1
            except (ConnectionClosed, RuntimeError, OSError) as e:
                # Мёртвое соединение не должно ломать рассылку остальным
                logger.debug(
                    "[ws] не удалось отправить сообщение пользователю %s: %s",
                    user_id,
                    e,
                )
        return sent

    async def handle_message(
        self, room_id: str, user_id: str, raw_message: str
    ) -> None:
        """Проверяет сообщение клиента и рассылает результат остальным."""
        try:
            message_size = len(raw_message.encode("utf-8"))
            if message_size > self.max_message_size:
                await self.send(
                    room_id,
                    user_id,
                    {
                        "type": "error",
                        "message": "Сообщение слишком большое",
                    },
                )
                return
            message = json.loads(raw_message)
        except (json.JSONDecodeError, TypeError):
            await self.send(
                room_id, user_id, {"type": "error", "message": "Некорректный JSON"}
            )
            return

        try:
            message = message_adapter.validate_python(message)
        except ValidationError:
            await self.send(
                room_id, user_id, {"type": "error", "message": "Некорректное сообщение"}
            )
            return

        message_type = message.type
        room = self.room_manager.get_or_create_room(room_id)
        if room is None:
            await self.send(
                room_id,
                user_id,
                {
                    "type": "error",
                    "message": "Комната не найдена",
                },
            )
            return

        if message_type == "draw":
            element = message.element.model_dump()

            if not element["id"]:
                element["id"] = uuid.uuid4().hex[:10]
            element["author_id"] = user_id
            room.add_element(element)
            await self.broadcast(
                room_id,
                {"type": "draw", "element": element, "from": user_id},
                exclude_user_id=user_id,
            )
        elif message_type == "clear":
            room.clear()
            await self.broadcast(
                room_id, {"type": "clear", "from": user_id}, exclude_user_id=user_id
            )
        elif message_type == "join":
            participant = room.participants.get(user_id)
            new_name = message.name
            if participant is not None and new_name:
                participant.name = new_name
            await self.broadcast(
                room_id,
                {
                    "type": "join",
                    "user": participant.model_dump() if participant else None,
                    "users": self.users(room_id),
                },
                exclude_user_id=user_id,
            )
        elif message_type == "leave":
            await self.broadcast(
                room_id,
                {"type": "leave", "user_id": user_id, "users": self.users(room_id)},
                exclude_user_id=user_id,
            )
        elif message_type == "ping":
            await self.send(room_id, user_id, {"type": "pong"})
        else:
            await self.send(
                room_id,
                user_id,
                {
                    "type": "error",
                    "message": f"Неизвестный тип сообщения: {message_type}",
                },
            )
