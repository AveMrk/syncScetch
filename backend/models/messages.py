"""Входящие WebSocket-сообщения клиента."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .figures import DrawingElement


class ClientMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DrawMessage(ClientMessage):
    type: Literal["draw"]
    element: DrawingElement


class JoinMessage(ClientMessage):
    type: Literal["join"]
    user_id: str | None = None
    name: str | None = None


class ClearMessage(ClientMessage):
    type: Literal["clear"]


class LeaveMessage(ClientMessage):
    type: Literal["leave"]


class PingMessage(ClientMessage):
    type: Literal["ping"]


IncomingMessage = Annotated[
    DrawMessage | JoinMessage | ClearMessage | LeaveMessage | PingMessage,
    Field(discriminator="type"),
]
