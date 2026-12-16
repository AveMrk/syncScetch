"""Pydantic-модели: элементы рисунка, участники комнаты, запросы API."""

import time
import uuid
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field

from .figures import DrawingElement as DrawingElement, Point


def new_id() -> str:
    """Короткий идентификатор для комнаты или элемента рисунка."""
    return uuid.uuid4().hex[:10]


class ToolType(str, Enum):
    freehand = "freehand"
    line = "line"
    rectangle = "rectangle"
    circle = "circle"
    text = "text"


class Participant(BaseModel):
    """Участник комнаты. Живёт только пока открыт WebSocket."""

    user_id: str
    name: str
    color: str = "#6b7280"
    joined_at: float = Field(default_factory=time.time)


class RoomListItem(BaseModel):
    """Краткая информация о комнате для списка на главной странице."""

    id: str
    name: str
    elements: int
    users: int


class CreateRoomRequest(BaseModel):
    name: Optional[str] = None
    room_id: Optional[str] = None
