"""Схемы элементов рисунка."""

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field


class DrawingBase(BaseModel):
    """Базовая модель фигуры"."""

    model_config = ConfigDict(extra="forbid", strict=True)

    id: str | None = None

    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")

    width: float = Field(gt=0, le=50, allow_inf_nan=False)


class Point(BaseModel):
    """Модель точки"."""

    model_config = ConfigDict(extra="forbid", strict=True)

    x: float = Field(ge=0, allow_inf_nan=False)
    y: float = Field(ge=0, allow_inf_nan=False)


class FreehandDrawing(DrawingBase):
    """Модель для фигуры "свободное рисование"."""

    type: Literal["freehand"]

    points: list[Point] = Field(min_length=1, max_length=1000)


class LineDrawing(DrawingBase):
    """Модель для линии."""

    type: Literal["line"]

    x1: float = Field(ge=0, allow_inf_nan=False)
    y1: float = Field(ge=0, allow_inf_nan=False)
    x2: float = Field(ge=0, allow_inf_nan=False)
    y2: float = Field(ge=0, allow_inf_nan=False)


class RectangleDrawing(DrawingBase):
    """Модель для квадрата."""

    type: Literal["rectangle"]

    x1: float = Field(ge=0, allow_inf_nan=False)
    y1: float = Field(ge=0, allow_inf_nan=False)

    x2: float = Field(ge=0, allow_inf_nan=False)
    y2: float = Field(ge=0, allow_inf_nan=False)

    width: float = Field(gt=0, allow_inf_nan=False)


class CircleDrawing(DrawingBase):
    """Модель для круга."""

    type: Literal["circle"]

    x1: float = Field(ge=0, allow_inf_nan=False)
    y1: float = Field(ge=0, allow_inf_nan=False)

    x2: float = Field(ge=0, allow_inf_nan=False)
    y2: float = Field(ge=0, allow_inf_nan=False)


class TextDrawing(DrawingBase):
    """Модель для текста."""

    type: Literal["text"]

    x1: float = Field(ge=0, allow_inf_nan=False)
    y1: float = Field(ge=0, allow_inf_nan=False)

    text: str = Field(min_length=1, max_length=500)


DrawingElement = Annotated[
    Union[
        FreehandDrawing,
        LineDrawing,
        RectangleDrawing,
        CircleDrawing,
        TextDrawing,
    ],
    Field(discriminator="type"),
]
