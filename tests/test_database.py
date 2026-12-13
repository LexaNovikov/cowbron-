import pytest

from src.database.booking import create_booking
import datetime


def to_time(str_time):
    return datetime.datetime.strptime(str_time, "%H:%M").time()


def to_date(str_date):
    return datetime.datetime.strptime(str_date, "%Y-%m-%d").date()


def test_create_booking_409(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [
        (4,),
        (1,),
        (4, "14:00", "15:00"),
    ]
    with pytest.raises(ValueError) as e:
        create_booking(
            4, 1, to_date("2026-11-21"), to_time("14:00"), to_time("15:00"), mock_conn
        )
    assert str(e.value) == "409 Conflict: Аудитория уже занята"
    assert cursor.execute.call_count == 3


def test_create_booking_201(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [(4,), (1,), None, (15,)]
    assert (
        create_booking(
            4, 1, to_date("2026-11-21"), to_time("18:00"), to_time("19:00"), mock_conn
        )
        == 15
    )
    assert cursor.execute.call_count == 4
    last_call = cursor.execute.call_args_list[-1]
    sql = last_call.args[0]
    assert "INSERT INTO bookings" in sql


def test_create_booking_404_room(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.return_value = None
    with pytest.raises(ValueError) as e:
        create_booking(
            999, 1, to_date("2026-11-21"), to_time("23:00"), to_time("23:01"), mock_conn
        )
    assert str(e.value) == "404 Not Found: Выбранной комнаты не существует"
    cursor.execute.assert_called_once()


def test_create_booking_404_user(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    cursor.fetchone.side_effect = [(4,), None]
    with pytest.raises(ValueError) as e:
        create_booking(
            4, 999, to_date("2026-11-21"), to_time("14:00"), to_time("15:00"), mock_conn
        )
    assert str(e.value) == "404 Not Found: Пользователя не существует"
    assert cursor.execute.call_count == 2


def test_create_booking_400(mock_cursor) -> None:
    mock_conn, cursor = mock_cursor
    with pytest.raises(ValueError) as e:
        create_booking(
            12, 1, to_date("2026-11-21"), to_time("23:59"), to_time("15:00"), mock_conn
        )
    assert (
        str(e.value) == "400 Bad Request: Конец бронирования должен быть позже начала"
    )
    cursor.execute.assert_not_called()
