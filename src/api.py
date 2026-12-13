from datetime import date, time

import dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import os
from src.database.booking import create_booking
from src.database.connection import db_connect

dotenv.load_dotenv()
app = FastAPI()


class RoomCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    capacity: int = Field(gt=0, le=300)


class RoomResponse(BaseModel):
    id: int
    name: str
    capacity: int


class BookingCreate(BaseModel):
    room_id: int = Field(gt=0)
    user_id: int = Field(gt=0)
    date: date
    start_time: time
    end_time: time


class BookingResponse(BaseModel):
    booking_id: int
    status: str


@app.post("/rooms", status_code=201)
def add_rooms(room: RoomCreate):
    with db_connect(os.getenv("DB_NAME_TEST")) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO rooms (name, capacity)
                VALUES (%s, %s)
                RETURNING id;
                """,
                (room.name, room.capacity),
            )
            room_id = cur.fetchone()[0]
    return {
        "name": room.name,
        "capacity": room.capacity,
        "room_id": room_id,
        "message": "Аудитория успешно создана",
    }


@app.get("/rooms", response_model=list[RoomResponse])
def get_rooms():
    with db_connect(os.getenv("DB_NAME_TEST")) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, capacity FROM rooms;
                """)
            rooms = cur.fetchall()
            return [
                {"id": room_id, "name": name, "capacity": capacity}
                for room_id, name, capacity in rooms
            ]


@app.get("/rooms/{room_id}", response_model=RoomResponse)
def get_room(room_id: int):
    with db_connect(os.getenv("DB_NAME_TEST")) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, capacity FROM rooms WHERE id = %s;
                """,
                (room_id,),
            )
            room = cur.fetchone()
            if room is None:
                raise HTTPException(status_code=404, detail="Room not found")
            return {"id": room[0], "name": room[1], "capacity": room[2]}


@app.post("/bookings", status_code=201, response_model=BookingResponse)
def create_booking_api(booking: BookingCreate):
    try:
        with db_connect(os.getenv("DB_NAME_TEST")) as conn:
            booking_id = create_booking(
                booking.room_id,
                booking.user_id,
                booking.date,
                booking.start_time,
                booking.end_time,
                conn,
            )
            return {"booking_id": booking_id, "status": "active"}
    except ValueError as e:
        match str(e):
            case "422 Неправильный формат даты или времени":
                raise HTTPException(
                    status_code=422, detail="422 Неправильный формат даты или времени"
                )
            case "400 Bad Request: Конец бронирования должен быть позже начала":
                raise HTTPException(
                    status_code=400,
                    detail="Bad Request: Конец бронирования должен быть позже начала",
                )
            case "404 Not Found: Выбранной комнаты не существует":
                raise HTTPException(
                    status_code=404, detail="Not Found: Выбранной комнаты не существует"
                )
            case "404 Not Found: Пользователя не существует":
                raise HTTPException(
                    status_code=404, detail="Not Found: Пользователя не существует"
                )
            case "409 Conflict: Аудитория уже занята":
                raise HTTPException(
                    status_code=409, detail="Conflict: Аудитория уже занята"
                )
            case _:
                raise HTTPException(status_code=500, detail="Server Error")
