"""Подключение к PostgreSQL через psycopg v3 с настройкой через SF_DB_."""

import os
import psycopg
from psycopg.rows import dict_row

DB_CONFIG = {
    "host": os.getenv("SF_DB_HOST", "localhost"),
    "port": int(os.getenv("SF_DB_PORT", "5432")),
    "dbname": os.getenv("SF_DB_NAME", "stockfinder"),
    "user": os.getenv("SF_DB_USER", "postgres"),
    "password": os.getenv("SF_DB_PASSWORD", "postgres"),
    "client_encoding": "UTF8",
}


def get_connection(as_dict: bool = False):
    """Открывает подключение к БД PostgreSQL.

    Args:
        as_dict: Если True, возвращает строки в виде словарей (`dict_row`).
    """
    if as_dict:
        return psycopg.connect(**DB_CONFIG, row_factory=dict_row)
    return psycopg.connect(**DB_CONFIG)
