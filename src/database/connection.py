import os
import pathlib

import dotenv
import psycopg

BASE_DIR = pathlib.Path(__file__).resolve().parents[2]
dotenv.load_dotenv(BASE_DIR / ".env")


def db_connect(db_name):
    return psycopg.connect(
        dbname=db_name,
        user=os.getenv("USER_NAME"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("HOST"),
    )

