import os

import pytest

from src.database.connection import db_connect

from src.database.booking import create_booking
import datetime


def to_time(str_time):
    return datetime.datetime.strptime(str_time, "%H:%M").time()


def to_date(str_date):
    return datetime.datetime.strptime(str_date, "%Y-%m-%d").date()


@pytest.fixture
def test_conn():
    dbname = os.getenv("DB_NAME_TEST")

    if dbname != "collegerooms_test":
        raise RuntimeError("Неверная тестовая база!")

    with db_connect(dbname) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database()")
            actual_db = cur.fetchone()[0]

        if actual_db != "collegerooms_test":
            raise RuntimeError("Подключение не к тестовой базе!")
        try:
            yield conn
        finally:
            conn.rollback()


@pytest.fixture
def test_data(test_conn):
    with test_conn.cursor() as cur:
        cur.execute("""
        INSERT INTO rooms (name, capacity)
        VALUES ('new_test_room', 50)
        RETURNING id;
        """)
        rooms_id = cur.fetchone()[0]
        cur.execute("""
        INSERT INTO users (name, email, role)
        VALUES ('lexa', 'lexa@gmail.com', 'student')
        RETURNING id;
        """)
        users_id = cur.fetchone()[0]
        return rooms_id, users_id


def test_current_database(test_conn):
    with test_conn.cursor() as cur:
        cur.execute("SELECT current_database();")
        actual_db = cur.fetchone()[0]
    assert actual_db == "collegerooms_test"


def test_insert_new_user(test_conn):
    with test_conn.cursor() as cur:
        user_id = cur.execute(
            "INSERT INTO users (name, email, role ) VALUES ('test_user2', 'test@gmail.coma', 'student') RETURNING id;"
        ).fetchone()[0]
        print(user_id)
        result = cur.execute(
            """
        SELECT id FROM users WHERE id = %s;
        """,
            (user_id,),
        ).fetchone()[0]
        assert result == user_id


def test_create_booking(test_conn, test_data):
    rooms_id, users_id = test_data
    booking_id = create_booking(
        rooms_id,
        users_id,
        to_date("2026-11-22"),
        to_time("12:00"),
        to_time("14:00"),
        test_conn,
    )
    with test_conn.cursor() as cur:
        result = cur.execute(
            "SELECT id, status FROM bookings WHERE id = %s;", (booking_id,)
        )
        assert result.fetchone() == (booking_id, "active")


def test_create_booking_409(test_conn, test_data):
    rooms_id, users_id = test_data
    create_booking(
        rooms_id,
        users_id,
        to_date("2026-11-22"),
        to_time("12:00"),
        to_time("14:00"),
        test_conn,
    )
    with pytest.raises(ValueError) as e:
        create_booking(
            rooms_id,
            users_id,
            to_date("2026-11-22"),
            to_time("13:00"),
            to_time("15:00"),
            test_conn,
        )
    assert str(e.value) == "409 Conflict: Аудитория уже занята"
    with test_conn.cursor() as cur:
        cur.execute(
            """
                    SELECT COUNT(*) FROM Bookings
                    WHERE room_id = %s AND status = 'active';
                    """,
            (rooms_id,),
        )
        assert cur.fetchone()[0] == 1


def test_create_booking_404_room(test_conn, test_data):
    room_id, user_id = test_data
    with test_conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM rooms
            WHERE id = %s;
            """,
            (room_id,),
        )
    with pytest.raises(ValueError) as e:
        create_booking(
            room_id,
            user_id,
            to_date("2026-11-22"),
            to_time("12:00"),
            to_time("14:00"),
            test_conn,
        )
    assert str(e.value) == "404 Not Found: Выбранной комнаты не существует"


def test_create_booking_404_user(test_conn, test_data):
    room_id, user_id = test_data
    with test_conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM users
            WHERE id = %s;
            """,
            (user_id,),
        )
    with pytest.raises(ValueError) as e:
        create_booking(
            room_id,
            user_id,
            to_date("2026-11-22"),
            to_time("12:00"),
            to_time("14:00"),
            test_conn,
        )
    assert str(e.value) == "404 Not Found: Пользователя не существует"
