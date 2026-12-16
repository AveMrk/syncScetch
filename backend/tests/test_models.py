"""Проверка типов числовых полей элементов рисунка."""

import pytest
from pydantic import TypeAdapter, ValidationError

from models import DrawingElement

adapter = TypeAdapter(DrawingElement)


@pytest.mark.parametrize("number", [2, 2.5])
def test_drawing_accepts_json_numbers(number):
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
