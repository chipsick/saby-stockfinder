"""Репозиторий остатков, журнала операций и аналитики."""

from decimal import Decimal
from db import get_connection


class StockRepository:
    """Репозиторий остатков, журнала операций и аналитики."""

    def list_locations_for_product(self, product_id: int) -> list[dict]:
        """Возвращает места хранения с ненулевым остатком для товара."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT l.location_id, l.name AS location_name, l.zone, l.rack, l.shelf, l.cell, s.quantity, s.updated_at
                    FROM stock s JOIN location l ON l.location_id = s.location_id
                    WHERE s.product_id = %s AND s.quantity > 0
                    ORDER BY l.name, l.zone, l.rack, l.shelf, l.cell
                    """,
                    (product_id,),
                )
                return list(cur.fetchall())

    def add_stock(self, product_id: int, location_id: int, qty: int, user_id: int) -> int:
        """Увеличивает остаток в месте хранения и пишет запись ADD в журнал."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO stock (product_id, location_id, quantity, updated_at) VALUES (%s, %s, %s, now())
                    ON CONFLICT (product_id, location_id) DO UPDATE SET quantity = stock.quantity + EXCLUDED.quantity, updated_at = now()
                    RETURNING quantity
                    """,
                    (product_id, location_id, qty),
                )
                new_qty = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO operation_log (user_id, product_id, location_id, qty_delta, operation_type) "
                    "VALUES (%s, %s, %s, %s, 'ADD')",
                    (user_id, product_id, location_id, qty),
                )
            conn.commit()
        return new_qty

    def remove_stock(self, product_id: int, location_id: int, qty: int, user_id: int) -> int:
        """Списывает остаток из места хранения и пишет запись REMOVE в журнал.

        При недостаточном остатке откатывает транзакцию и выбрасывает ValueError.
        """
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE stock SET quantity = quantity - %s, updated_at = now()
                    WHERE product_id = %s AND location_id = %s AND quantity >= %s
                    RETURNING quantity
                    """,
                    (qty, product_id, location_id, qty),
                )
                updated = cur.fetchone()
                if not updated:
                    conn.rollback()
                    raise ValueError("Недостаточно остатка в месте")
                new_qty = updated[0]
                cur.execute(
                    "INSERT INTO operation_log (user_id, product_id, location_id, qty_delta, operation_type) "
                    "VALUES (%s, %s, %s, %s, 'REMOVE')",
                    (user_id, product_id, location_id, -qty),
                )
            conn.commit()
        return new_qty

    def get_total_value(self) -> Decimal:
        """Возвращает суммарную стоимость всех остатков на складе."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COALESCE(SUM(s.quantity * p.price), 0) FROM stock s JOIN product p ON s.product_id = p.product_id")
                val = cur.fetchone()[0]
        return Decimal(str(val or 0))

    def get_summary_counts(self) -> tuple[int, int, int]:
        """Возвращает кортеж (число товаров, число мест, всего единиц)."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS cnt FROM product")
                products_count = cur.fetchone()["cnt"]
                cur.execute("SELECT COUNT(*) AS cnt FROM location")
                locations_count = cur.fetchone()["cnt"]
                cur.execute("SELECT COALESCE(SUM(quantity), 0) AS total_units FROM stock")
                total_units = cur.fetchone()["total_units"]
        return products_count, locations_count, total_units

    def get_low_stock(self) -> list[dict]:
        """Возвращает товары, суммарный остаток которых ниже min_stock."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.product_id, p.name, p.sku, p.min_stock, COALESCE(SUM(s.quantity), 0) AS current_qty
                    FROM product p LEFT JOIN stock s ON s.product_id = p.product_id
                    GROUP BY p.product_id, p.name, p.sku, p.min_stock
                    HAVING COALESCE(SUM(s.quantity), 0) < p.min_stock
                    ORDER BY current_qty ASC, p.name
                    """
                )
                return list(cur.fetchall())

    def get_recent_operations(self, limit: int = 12) -> list[dict]:
        """Возвращает последние записи журнала операций."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT ol.operation_id, ol.operation_type, ol.qty_delta, ol.created_at,
                           p.name AS product_name, l.name AS location_name, COALESCE(u.login, 'system') AS user_login
                    FROM operation_log ol
                    JOIN product p ON p.product_id = ol.product_id
                    JOIN location l ON l.location_id = ol.location_id
                    LEFT JOIN app_user u ON u.user_id = ol.user_id
                    ORDER BY ol.operation_id DESC LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())
