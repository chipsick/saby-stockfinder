from decimal import Decimal
from db import get_connection


class StockService:
    def __init__(self, default_user_id: int = 1):
        self._default_user_id = default_user_id

    @property
    def default_user_id(self) -> int:
        return self._default_user_id

    @default_user_id.setter
    def default_user_id(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValueError("ID пользователя должен быть больше 0")
        self._default_user_id = value

    @staticmethod
    def _check_qty(qty: int) -> int:
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValueError("Количество должно быть больше 0")
        return qty

    @staticmethod
    def _parse_price(price) -> Decimal:
        try:
            val = Decimal(str(price).replace(",", ".").strip())
        except Exception as exc:
            raise ValueError("Некорректная цена") from exc
        if val < 0:
            raise ValueError("Цена не может быть меньше 0")
        return val

    def search_products_with_locations(self, query: str = "") -> list[dict]:
        needle = (query or "").strip().lower()
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        p.product_id,
                        p.name AS product_name,
                        p.sku,
                        p.unit,
                        p.category,
                        p.price,
                        p.min_stock,
                        s.location_id,
                        l.name AS location_name,
                        l.zone,
                        l.rack,
                        l.shelf,
                        l.cell,
                        COALESCE(s.quantity, 0) AS quantity
                    FROM product p
                    LEFT JOIN stock s    ON s.product_id  = p.product_id
                    LEFT JOIN location l ON l.location_id = s.location_id
                    ORDER BY p.name, l.name NULLS LAST, l.zone, l.rack, l.shelf, l.cell
                    """
                )
                rows = list(cur.fetchall())

        if not needle:
            return rows

        return [
            r
            for r in rows
            if needle in (r["product_name"] or "").lower()
            or needle in (r["sku"] or "").lower()
        ]

    def get_product_locations_by_id(self, product_id: int) -> dict:
        if not isinstance(product_id, int) or isinstance(product_id, bool) or product_id <= 0:
            raise ValueError("ID товара должен быть больше 0")

        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        p.product_id,
                        p.name,
                        p.sku,
                        p.unit,
                        p.category,
                        p.price,
                        p.min_stock,
                        sup.name AS supplier_name
                    FROM product p
                    LEFT JOIN supplier sup ON sup.supplier_id = p.supplier_id
                    WHERE p.product_id = %s
                    """,
                    (product_id,),
                )
                product = cur.fetchone()
                if not product:
                    raise ValueError(f"Товар с ID {product_id} не найден")

                cur.execute(
                    """
                    SELECT
                        l.location_id,
                        l.name AS location_name,
                        l.zone,
                        l.rack,
                        l.shelf,
                        l.cell,
                        s.quantity,
                        s.updated_at
                    FROM stock s
                    JOIN location l ON l.location_id = s.location_id
                    WHERE s.product_id = %s AND s.quantity > 0
                    ORDER BY l.name, l.zone, l.rack, l.shelf, l.cell
                    """,
                    (product_id,),
                )
                locations = list(cur.fetchall())

        total_qty = sum(row["quantity"] for row in locations)
        return {
            "product": product,
            "locations": locations,
            "total_quantity": total_qty,
        }

    def list_products(self) -> list[dict]:
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT product_id, name, sku, unit, category, price FROM product ORDER BY name, product_id"
                )
                return list(cur.fetchall())

    def list_locations(self) -> list[dict]:
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT location_id, name, zone, rack, shelf, cell FROM location ORDER BY name, zone, rack, shelf, cell"
                )
                return list(cur.fetchall())

    def list_suppliers(self) -> list[dict]:
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT supplier_id, name, inn, phone FROM supplier ORDER BY name")
                return list(cur.fetchall())

    def add_product(
        self,
        name: str,
        sku: str,
        unit: str = "шт",
        category: str | None = None,
        supplier_id: int | None = None,
        price=0.0,
        min_stock: int = 10,
    ) -> int:
        p_name = (name or "").strip()
        p_sku = (sku or "").strip()
        p_unit = (unit or "шт").strip() or "шт"
        p_cat = (category or "").strip() or None
        p_price = self._parse_price(price)

        if not p_name or not p_sku:
            raise ValueError("Заполните название и SKU")
        if min_stock < 0:
            raise ValueError("Минимальный остаток не может быть меньше 0")

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM product WHERE LOWER(sku) = LOWER(%s) LIMIT 1",
                    (p_sku,),
                )
                if cur.fetchone():
                    raise ValueError(f"SKU {p_sku} уже существует")

                cur.execute(
                    """
                    INSERT INTO product (name, sku, unit, category, supplier_id, price, min_stock)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING product_id
                    """,
                    (p_name, p_sku, p_unit, p_cat, supplier_id, p_price, min_stock),
                )
                product_id = cur.fetchone()[0]
            conn.commit()
        return product_id

    def add_location(
        self,
        name: str,
        zone: str = "-",
        rack: str = "-",
        shelf: str = "-",
        cell: str = "-",
    ) -> int:
        loc_name = (name or "").strip()
        if not loc_name:
            raise ValueError("Укажите название места")

        z = (zone or "-").strip() or "-"
        r = (rack or "-").strip() or "-"
        s = (shelf or "-").strip() or "-"
        c = (cell or "-").strip() or "-"

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO location (name, zone, rack, shelf, cell)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (name, zone, rack, shelf, cell)
                    DO UPDATE SET name = EXCLUDED.name
                    RETURNING location_id
                    """,
                    (loc_name, z, r, s, c),
                )
                loc_id = cur.fetchone()[0]
            conn.commit()
        return loc_id

    def add_stock(
        self, product_id: int, location_id: int, qty: int, user_id: int | None = None
    ) -> int:
        qty = self._check_qty(qty)
        uid = user_id if user_id is not None else self._default_user_id

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO stock (product_id, location_id, quantity, updated_at)
                    VALUES (%s, %s, %s, now())
                    ON CONFLICT (product_id, location_id)
                    DO UPDATE SET
                        quantity = stock.quantity + EXCLUDED.quantity,
                        updated_at = now()
                    RETURNING quantity
                    """,
                    (product_id, location_id, qty),
                )
                row = cur.fetchone()
                new_qty = row[0] if row else qty

                cur.execute(
                    """
                    INSERT INTO operation_log (user_id, product_id, location_id, qty_delta, operation_type)
                    VALUES (%s, %s, %s, %s, 'ADD')
                    """,
                    (uid, product_id, location_id, qty),
                )
            conn.commit()
        return new_qty

    def remove_stock(
        self, product_id: int, location_id: int, qty: int, user_id: int | None = None
    ) -> int:
        qty = self._check_qty(qty)
        uid = user_id if user_id is not None else self._default_user_id

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE stock
                    SET quantity = quantity - %s,
                        updated_at = now()
                    WHERE product_id = %s
                      AND location_id = %s
                      AND quantity >= %s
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
                    """
                    INSERT INTO operation_log (user_id, product_id, location_id, qty_delta, operation_type)
                    VALUES (%s, %s, %s, %s, 'REMOVE')
                    """,
                    (uid, product_id, location_id, -qty),
                )
            conn.commit()
        return new_qty

    def get_products_with_suppliers(self) -> list[dict]:
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        p.product_id,
                        p.name,
                        p.sku,
                        p.unit,
                        p.category,
                        p.price,
                        p.min_stock,
                        COALESCE(sup.name, 'Не указан') AS supplier_name,
                        COALESCE(SUM(s.quantity), 0) AS total_qty
                    FROM product p
                    LEFT JOIN supplier sup ON p.supplier_id = sup.supplier_id
                    LEFT JOIN stock s    ON p.product_id = s.product_id
                    GROUP BY p.product_id, p.name, p.sku, p.unit, p.category, p.price, p.min_stock, sup.name
                    ORDER BY p.product_id
                    """
                )
                return list(cur.fetchall())

    def get_total_stock_value(self) -> Decimal:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COALESCE(SUM(s.quantity * p.price), 0)
                    FROM stock s
                    JOIN product p ON s.product_id = p.product_id
                    """
                )
                val = cur.fetchone()[0]
        return Decimal(str(val or 0))

    def get_analytics_summary(self) -> dict:
        total_value = self.get_total_stock_value()
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS cnt FROM product")
                products_count = cur.fetchone()["cnt"]

                cur.execute("SELECT COUNT(*) AS cnt FROM location")
                locations_count = cur.fetchone()["cnt"]

                cur.execute("SELECT COALESCE(SUM(quantity), 0) AS total_units FROM stock")
                total_units = cur.fetchone()["total_units"]

                cur.execute(
                    """
                    SELECT
                        p.product_id,
                        p.name,
                        p.sku,
                        p.min_stock,
                        COALESCE(SUM(s.quantity), 0) AS current_qty
                    FROM product p
                    LEFT JOIN stock s ON s.product_id = p.product_id
                    GROUP BY p.product_id, p.name, p.sku, p.min_stock
                    HAVING COALESCE(SUM(s.quantity), 0) < p.min_stock
                    ORDER BY current_qty ASC, p.name
                    """
                )
                low_stock = list(cur.fetchall())

        return {
            "total_value": total_value,
            "products_count": products_count,
            "locations_count": locations_count,
            "total_units": total_units,
            "low_stock": low_stock,
        }

    def get_recent_operations(self, limit: int = 12) -> list[dict]:
        with get_connection(as_dict=True) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        ol.operation_id,
                        ol.operation_type,
                        ol.qty_delta,
                        ol.created_at,
                        p.name AS product_name,
                        l.name AS location_name,
                        COALESCE(u.login, 'system') AS user_login
                    FROM operation_log ol
                    JOIN product p  ON p.product_id = ol.product_id
                    JOIN location l ON l.location_id = ol.location_id
                    LEFT JOIN app_user u ON u.user_id = ol.user_id
                    ORDER BY ol.operation_id DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())