"""Разбор клиентских сообщений WebSocket и выполнение команд протокола."""

import json
import uuid
from typing import Protocol

from pydantic import TypeAdapter, ValidationError

from .models.messages import (
    ClearMessage,
    DrawMessage,
    IncomingMessage,
    JoinMessage,
    LeaveMessage,
    PingMessage,
)
from .room_manager import RoomManager

message_adapter = TypeAdapter(IncomingMessage)


class ConnectionOperations(Protocol):  # pylint: disable=unnecessary-ellipsis
    """Операции транспорта, нужные обработчику команд."""

    async def send(self, room_id: str, user_id: str, message: dict) -> None:
        """Отправляет событие одному подключённому пользователю."""
        ...  # pylint: disable=unnecessary-ellipsis

    async def broadcast(
        self, room_id: str, message: dict, exclude_user_id: str | None = None
    ) -> int:
        """Рассылает событие по комнате с необязательным исключением автора."""
        ...  # pylint: disable=unnecessary-ellipsis

    def users(self, room_id: str) -> list[dict]:
        """Возвращает сериализованный список участников комнаты."""
        ...  # pylint: disable=unnecessary-ellipsis


class MessageHandler:  # pylint: disable=too-few-public-methods
    """Валидирует клиентские команды и применяет их к комнате."""

    def __init__(
        self,
        connections: ConnectionOperations,
        room_manager: RoomManager,
        max_message_size: int,
    ) -> None:
        """Создаёт обработчик с транспортом, хранилищем комнат и лимитом кадра."""
        self.connections = connections
        self.room_manager = room_manager
        self.max_message_size = max_message_size

    async def handle(self, room_id: str, user_id: str, raw_message: str) -> None:
        """Проверяет команду и применяет её к комнате или отвечает ошибкой."""
        message, error = self._parse(raw_message)
        if error is not None:
            await self.connections.send(
                room_id, user_id, {"type": "error", "message": error}
            )
            return
        if message is None:
            return

        room = self.room_manager.get_or_create_room(room_id)
        if isinstance(message, DrawMessage):
            element = message.element.model_dump()
            if not element["id"]:
                element["id"] = uuid.uuid4().hex[:10]
            element["author_id"] = user_id
            room.add_element(element)
            await self.connections.broadcast(
                room_id,
                {"type": "draw", "element": element, "from": user_id},
                exclude_user_id=user_id,
            )
        elif isinstance(message, ClearMessage):
            room.clear()
            await self.connections.broadcast(
                room_id, {"type": "clear", "from": user_id}, exclude_user_id=user_id
            )
        elif isinstance(message, JoinMessage):
            participant = room.participants.get(user_id)
            if participant is not None and message.name:
                participant.name = message.name
            await self.connections.broadcast(
                room_id,
                {
                    "type": "join",
                    "user": participant.model_dump() if participant else None,
                    "users": self.connections.users(room_id),
                },
                exclude_user_id=user_id,
            )
        elif isinstance(message, LeaveMessage):
            await self.connections.broadcast(
                room_id,
                {
                    "type": "leave",
                    "user_id": user_id,
                    "users": self.connections.users(room_id),
                },
                exclude_user_id=user_id,
            )
        elif isinstance(message, PingMessage):
            await self.connections.send(room_id, user_id, {"type": "pong"})

    def _parse(self, raw_message: str) -> tuple[IncomingMessage | None, str | None]:
        """Возвращает типизированную команду либо текст ошибки протокола."""
        try:
            if len(raw_message.encode("utf-8")) > self.max_message_size:
                return None, "Сообщение слишком большое"
            payload = json.loads(raw_message)
        except (json.JSONDecodeError, TypeError):
            return None, "Некорректный JSON"

        try:
            return message_adapter.validate_python(payload), None
        except ValidationError:
            return None, "Некорректное сообщение"
