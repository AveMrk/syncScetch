"""Входящие WebSocket-сообщения клиента."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .figures import DrawingElement


class ClientMessage(BaseModel):
    """Базовая модель сообщения."""

    model_config = ConfigDict(extra="forbid", strict=True)


class DrawMessage(ClientMessage):
    """Модель сообщения с нарисованным элементом."""

    type: Literal["draw"]
    element: DrawingElement


class JoinMessage(ClientMessage):
    """Модель сообщения с вступлением в комнату."""

    type: Literal["join"]
    user_id: str | None = None
    name: str | None = None


class ClearMessage(ClientMessage):
    """Модель сообщения-очищения холста."""

    type: Literal["clear"]


class LeaveMessage(ClientMessage):
    """Модель сообщения с выходом из комнаты."""

    type: Literal["leave"]


class PingMessage(ClientMessage):
    """Модель сообщения для пинга."""

    type: Literal["ping"]


IncomingMessage = Annotated[
    DrawMessage | JoinMessage | ClearMessage | LeaveMessage | PingMessage,
    Field(discriminator="type"),
]
