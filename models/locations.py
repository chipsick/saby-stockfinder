"""Репозиторий мест хранения."""

from db import get_connection


class LocationRepository:
    """Репозиторий для работы с местами хранения в БД."""

    def list_locations(self) -> list[dict]:
        """Возвращает список всех мест хранения."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT location_id, name, zone, rack, shelf, cell "
                    "FROM location ORDER BY name, zone, rack, shelf, cell"
                )
                return list(cur.fetchall())

    def create_or_get(self, name: str, zone: str, rack: str, shelf: str, cell: str) -> int:
        """Создаёт место хранения или возвращает ID существующего."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO location (name, zone, rack, shelf, cell) VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (name, zone, rack, shelf, cell) DO UPDATE SET name = EXCLUDED.name
                    RETURNING location_id
                    """,
                    (name, zone, rack, shelf, cell),
                )
                loc_id = cur.fetchone()[0]
            conn.commit()
        return loc_id
