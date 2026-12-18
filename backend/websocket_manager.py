"""Управление WebSocket-соединениями и рассылка событий между клиентами."""

import json
import logging
from typing import Dict, List, Optional

from fastapi import WebSocket
from websockets.exceptions import ConnectionClosed

from .message_handler import MessageHandler
from .room_manager import RoomManager

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Хранит активные соединения: room_id -> {user_id: WebSocket}."""

    def __init__(self, room_manager: RoomManager) -> None:
        self.room_manager = room_manager
        self.max_message_size = 64 * 1024
        self.connections: Dict[str, Dict[str, WebSocket]] = {}
        self.message_handler = MessageHandler(self, room_manager, self.max_message_size)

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
        """Совместимый публичный вход для обработки клиентского сообщения."""
        await self.message_handler.handle(room_id, user_id, raw_message)
