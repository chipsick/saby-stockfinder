"""Инициализация схемы таблиц и индексов PostgreSQL для StockFinder."""

from db import get_connection

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS supplier (
    supplier_id SERIAL PRIMARY KEY,
    name        VARCHAR(200) NOT NULL CHECK (length(trim(name)) > 0),
    inn         VARCHAR(12),
    phone       VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS location (
    location_id  SERIAL PRIMARY KEY,
    name         VARCHAR(100) NOT NULL CHECK (length(trim(name)) > 0),
    zone         VARCHAR(50)  NOT NULL DEFAULT '-',
    rack         VARCHAR(20)  NOT NULL DEFAULT '-',
    shelf        VARCHAR(20)  NOT NULL DEFAULT '-',
    cell         VARCHAR(20)  NOT NULL DEFAULT '-',
    UNIQUE (name, zone, rack, shelf, cell)
);

CREATE TABLE IF NOT EXISTS app_user (
    user_id    SERIAL PRIMARY KEY,
    login      VARCHAR(50) UNIQUE NOT NULL,
    full_name  VARCHAR(150),
    role       VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'storekeeper', 'viewer'))
);

CREATE TABLE IF NOT EXISTS product (
    product_id   SERIAL PRIMARY KEY,
    name         VARCHAR(200) NOT NULL CHECK (length(trim(name)) > 0),
    sku          VARCHAR(50) NOT NULL CHECK (length(trim(sku)) > 0),
    unit         VARCHAR(20) NOT NULL DEFAULT 'шт',
    category     VARCHAR(100),
    supplier_id  INT REFERENCES supplier(supplier_id) ON DELETE SET NULL,
    price        NUMERIC(10, 2) NOT NULL DEFAULT 0.00 CHECK (price >= 0),
    min_stock    INT NOT NULL DEFAULT 10 CHECK (min_stock >= 0),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE product
    ADD COLUMN IF NOT EXISTS min_stock INT NOT NULL DEFAULT 10 CHECK (min_stock >= 0);

CREATE INDEX IF NOT EXISTS idx_product_name_lower ON product (lower(name));
CREATE UNIQUE INDEX IF NOT EXISTS idx_product_sku_lower ON product (lower(sku));

CREATE TABLE IF NOT EXISTS stock (
    product_id   INT NOT NULL REFERENCES product(product_id) ON DELETE RESTRICT,
    location_id  INT NOT NULL REFERENCES location(location_id) ON DELETE RESTRICT,
    quantity     INT NOT NULL CHECK (quantity >= 0),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (product_id, location_id)
);

CREATE TABLE IF NOT EXISTS operation_log (
    operation_id   SERIAL PRIMARY KEY,
    user_id        INT REFERENCES app_user(user_id) ON DELETE SET NULL,
    product_id     INT NOT NULL REFERENCES product(product_id) ON DELETE RESTRICT,
    location_id    INT NOT NULL REFERENCES location(location_id) ON DELETE RESTRICT,
    qty_delta      INT NOT NULL,
    operation_type VARCHAR(20) NOT NULL CHECK (operation_type IN ('ADD', 'REMOVE', 'ADJUST')),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def init_schema() -> None:
    """Создаёт таблицы, ограничения и индексы в базе данных, если их ещё нет."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLES_SQL)
        conn.commit()


if __name__ == "__main__":
    try:
        init_schema()
        print("Таблицы и индексы готовы.")
    except Exception as exc:
        print(f"Ошибка: {exc}")
