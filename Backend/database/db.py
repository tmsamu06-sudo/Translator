import os
from contextlib import closing, contextmanager

import psycopg2
from dotenv import load_dotenv

load_dotenv()


@contextmanager
def transaction():
    connection = psycopg2.connect(
        host=os.getenv("DB_HOST"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT"),
    )
    # psycopg2 commits on success and rolls back on error, but leaves closing to us.
    with closing(connection), connection, connection.cursor() as cursor:
        yield cursor
