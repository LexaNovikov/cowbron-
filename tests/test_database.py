import datetime
from unittest.mock import MagicMock

import pytest

from src.database.booking import create_booking, to_datetime


def test_to_datetime() -> None:
    assert to_datetime("2026-11-21", "14:40") == datetime.datetime(2026, 11, 21, 14, 40)


def test_to_datetime_error() -> None:
    with pytest.raises(ValueError) as e:
        to_datetime("piska", "")
    assert str(e.value) == "time data 'piska ' does not match format '%Y-%m-%d %H:%M'"


def test_create_booking_409(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [
        (4,),
        (1,),
        (4, "14:00", "15:00"),
    ]
    with pytest.raises(ValueError) as e:
        create_booking(4, 1, "2026-11-21", "14:00", "15:00", mock_conn)
    assert str(e.value) == "409 Conflict: Аудитория уже занята"
    assert cursor.execute.call_count == 3


def test_create_booking_201(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [(4,), (1,), None, (15,)]
    assert create_booking(4, 1, "2026-11-21", "18:00", "19:00", mock_conn) == 15
    assert cursor.execute.call_count == 4
    last_call = cursor.execute.call_args_list[-1]
    sql = last_call.args[0]
    assert "INSERT INTO bookings" in sql



def test_create_booking_404_room(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.return_value = None
    with pytest.raises(ValueError) as e:
        create_booking(999, 1, "2026-11-21", "23:00", "23:01", mock_conn)
    assert str(e.value) == "404 Not Found: Выбранной комнаты не существует"
    cursor.execute.assert_called_once()


def test_create_booking_404_user(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [
        (4,),
        None
    ]
    with pytest.raises(ValueError) as e:
        create_booking(4, 999, "2026-11-21", "14:00", "15:00", mock_conn)
    assert str(e.value) == "404 Not Found: Пользователя не существует"
    assert cursor.execute.call_count == 2



def test_create_booking_400(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    with pytest.raises(ValueError) as e:
        create_booking(12, 1, "2026-11-21", "23:59", "15:00", mock_conn)
    assert (
        str(e.value) == "400 Bad Request: Конец бронирования должен быть позже начала"
    )
    cursor.execute.assert_not_called()
