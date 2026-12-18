"""Проверка типов числовых полей элементов рисунка."""

import pytest
from pydantic import TypeAdapter, ValidationError

from backend.models.figures import DrawingElement

adapter = TypeAdapter(DrawingElement)


@pytest.mark.parametrize("number", [2, 2.5])
def test_drawing_accepts_json_numbers(number):
    """
    Проверяет, что валидатор корректно принимает числовые
    значения из JSON (в том числе float)
    для параметров фигуры freehand.

    Сценарий:
    - В payload передаются одинаковые числовые значения `number`
    в полях width, x и y.
    - Вызывается adapter.validate_python, который должен успешно
    отработать без исключений.
    - Проверяется, что все три значения (width, points[0].x, points[0].y) равны
    переданному `number`.
    Параметры:
    number (int | float): числовое значение, допустимое для JSON
    (например, 10, 3.14, -5.0).

    Ожидаемый результат:
    - ValidationError не выбрасывается.
    - element.width == element.points[0].x == element.points[0].y == number.
    """
    element = adapter.validate_python(
        {
            "type": "freehand",
            "color": "#111827",
            "width": number,
            "points": [{"x": number, "y": number}],
        }
    )
    assert element.width == element.points[0].x == element.points[0].y == number


@pytest.mark.parametrize("value", ["2", True, False, None])
@pytest.mark.parametrize("field", ["width", "x1", "y1", "x2", "y2"])
def test_drawing_rejects_non_numeric_fields(field, value):
    """
    Проверяет, что валидатор отклоняет не числовые значения в полях фигуры.

    Сценарий:
        - Берётся базовый payload для прямоугольника.
        - В поле `field` подставляется не числовое значение `value`.
        - Ожидается ValidationError, где первая ошибка указывает на поле
          ("rectangle", field).

    Параметры:
        field (str): имя поля в payload (например, "x1", "width").
        value: не числовое значение, которое должно вызвать ошибку валидации.

    Ожидаемый результат:
        ValidationError с ошибкой, локализованной как ("rectangle", field).
    """
    payload = {
        "type": "rectangle",
        "color": "#111827",
        "width": 2,
        "x1": 0,
        "y1": 1.5,
        "x2": 10,
        "y2": 20,
    }
    payload[field] = value
    with pytest.raises(ValidationError) as exc:
        adapter.validate_python(payload)
    assert exc.value.errors()[0]["loc"] == ("rectangle", field)


@pytest.mark.parametrize("value", ["2", True, False, None])
@pytest.mark.parametrize("axis", ["x", "y"])
def test_freehand_rejects_non_numeric_coordinates(axis, value):
    """
    Проверяет, что валидатор отклоняет не числовые значения
    в координатах точек для freehand.

    Сценарий:
    - Создаётся базовая точка {"x": 0, "y": 1.5}.
    - В координату, указанную через `axis` ("x" или "y"), подставляется не
    числовое значение `value`.
    - Точка помещается в список points внутри payload типа "freehand".
    - Ожидается ValidationError, где первая ошибка локализована как
        ("freehand", "points", 0, axis).

    Параметры:
    axis (str): ось координаты для проверки ("x" или "y").
    value: не числовое значение, которое должно вызвать ошибку валидации.

    Ожидаемый результат:
    ValidationError с ошибкой, локализованной как ("freehand", "points", 0, axis).
    """
    point = {"x": 0, "y": 1.5}
    point[axis] = value
    with pytest.raises(ValidationError) as exc:
        adapter.validate_python(
            {
                "type": "freehand",
                "color": "#111827",
                "width": 2,
                "points": [point],
            }
        )
    assert exc.value.errors()[0]["loc"] == ("freehand", "points", 0, axis)


@pytest.mark.parametrize("width", [0, -0.1, 50.1, float("inf"), float("nan")])
def test_drawing_rejects_width_outside_supported_range(width):
    """Толщина линии должна быть конечной и лежать в допустимом диапазоне."""
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "type": "line",
                "color": "#111827",
                "width": width,
                "x1": 0,
                "y1": 0,
                "x2": 1,
                "y2": 1,
            }
        )


@pytest.mark.parametrize("text", ["", "x" * 501])
def test_text_rejects_empty_or_oversized_content(text):
    """Текстовый элемент ограничен схемой по длине от 1 до 500 символов."""
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "type": "text",
                "color": "#111827",
                "width": 2,
                "x1": 0,
                "y1": 0,
                "text": text,
            }
        )


def test_text_accepts_maximum_supported_content_length():
    """Граница максимальной длины текста включительна."""
    element = adapter.validate_python(
        {
            "type": "text",
            "color": "#111827",
            "width": 2,
            "x1": 0,
            "y1": 0,
            "text": "x" * 500,
        }
    )
    assert len(element.text) == 500


@pytest.mark.parametrize("point_count", [0, 1001])
def test_freehand_rejects_point_count_outside_supported_range(point_count):
    """Свободный рисунок должен содержать от 1 до 1000 точек."""
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {
                "type": "freehand",
                "color": "#111827",
                "width": 2,
                "points": [{"x": 0, "y": 0}] * point_count,
            }
        )
