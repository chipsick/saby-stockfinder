"""Репозиторий товаров и поставщиков."""

from decimal import Decimal
from db import get_connection


class ProductRepository:
    """Репозиторий для работы с товарами и поставщиками в БД."""

    def list_products(self) -> list[dict]:
        """Возвращает список товаров для выбора в интерфейсе."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT product_id, name, sku, unit, category, price "
                    "FROM product ORDER BY name, product_id"
                )
                return list(cur.fetchall())

    def list_suppliers(self) -> list[dict]:
        """Возвращает список поставщиков."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT supplier_id, name, inn, phone FROM supplier ORDER BY name")
                return list(cur.fetchall())

    def get_by_id(self, product_id: int) -> dict | None:
        """Возвращает карточку товара с поставщиком по ID или None."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.product_id, p.name, p.sku, p.unit, p.category, p.price, p.min_stock, sup.name AS supplier_name
                    FROM product p LEFT JOIN supplier sup ON sup.supplier_id = p.supplier_id
                    WHERE p.product_id = %s
                    """,
                    (product_id,),
                )
                return cur.fetchone()

    def exists_sku(self, sku: str) -> bool:
        """Проверяет, существует ли товар с таким SKU (без учёта регистра)."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM product WHERE LOWER(sku) = LOWER(%s) LIMIT 1", (sku,))
                return cur.fetchone() is not None

    def create(
        self,
        name: str,
        sku: str,
        unit: str,
        category: str | None,
        supplier_id: int | None,
        price: Decimal,
        min_stock: int,
    ) -> int:
        """Создаёт запись товара и возвращает его ID."""
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO product (name, sku, unit, category, supplier_id, price, min_stock) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING product_id",
                    (name, sku, unit, category, supplier_id, price, min_stock),
                )
                product_id = cur.fetchone()[0]
            conn.commit()
        return product_id

    def list_with_suppliers_and_totals(self) -> list[dict]:
        """Возвращает товары с поставщиками и суммарным остатком по складу."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.product_id, p.name, p.sku, p.unit, p.category, p.price, p.min_stock,
                           COALESCE(sup.name, 'Не указан') AS supplier_name, COALESCE(SUM(s.quantity), 0) AS total_qty
                    FROM product p
                    LEFT JOIN supplier sup ON p.supplier_id = sup.supplier_id
                    LEFT JOIN stock s    ON p.product_id = s.product_id
                    GROUP BY p.product_id, p.name, p.sku, p.unit, p.category, p.price, p.min_stock, sup.name
                    ORDER BY p.product_id
                    """
                )
                return list(cur.fetchall())

    def search_with_locations(self) -> list[dict]:
        """Возвращает строки товаров с привязкой к местам хранения и остаткам."""
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.product_id, p.name AS product_name, p.sku, p.unit, p.category, p.price, p.min_stock,
                           s.location_id, l.name AS location_name, l.zone, l.rack, l.shelf, l.cell, COALESCE(s.quantity, 0) AS quantity
                    FROM product p
                    LEFT JOIN stock s    ON s.product_id  = p.product_id
                    LEFT JOIN location l ON l.location_id = s.location_id
                    ORDER BY p.name, l.name NULLS LAST, l.zone, l.rack, l.shelf, l.cell
                    """
                )
                return list(cur.fetchall())
