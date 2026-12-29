import os
from contextlib import asynccontextmanager

import psycopg
from dotenv import load_dotenv

load_dotenv()


@asynccontextmanager
async def transaction():
    connection = await psycopg.AsyncConnection.connect(
        host=os.getenv("DB_HOST"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT"),
    )

    async with connection, connection.cursor() as cursor:
        yield cursor
