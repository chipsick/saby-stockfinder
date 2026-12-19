"""Наполнение базы данных StockFinder демонстрационными данными."""

from db import get_connection
from schema import init_schema

SUPPLIERS = [
    ("ФармДистрибуция", "7701234567", "+7(495)123-45-67"),
    ("МедТехСнаб", "7809876543", "+7(812)987-65-43"),
    ("СкладСнабПро", "5012345678", "+7(499)555-22-11"),
    ("РегионМедПоставка", "6671122334", "+7(343)310-44-18"),
]

PRODUCTS = [
    ("Парацетамол 500 мг", "SKU-001", "уп", "Лекарства", 1, 150.50, 30),
    ("Бинт стерильный 7x14", "SKU-002", "шт", "Перевязочные", 2, 45.00, 25),
    ("Перчатки нитриловые M", "SKU-003", "пара", "Средства защиты", 2, 12.80, 40),
    ("Антисептик спиртовой 1 л", "SKU-004", "шт", "Дезинфекция", 3, 320.00, 15),
    ("Ибупрофен 200 мг №20", "SKU-005", "уп", "Лекарства", 1, 185.00, 20),
    ("Шприц 5 мл одноразовый", "SKU-006", "шт", "Расходники", 2, 8.50, 100),
    ("Салфетки спиртовые №100", "SKU-007", "уп", "Дезинфекция", 3, 210.00, 15),
    ("Пластырь бактерицидный", "SKU-008", "шт", "Перевязочные", 4, 24.00, 50),
    ("Термометр электронный", "SKU-009", "шт", "Медтехника", 4, 540.00, 10),
    ("Маска медицинская трёхслойная", "SKU-010", "уп", "Средства защиты", 3, 95.00, 25),
]

LOCATIONS = [
    ("Основной склад", "A", "1", "2", "01"),
    ("Основной склад", "A", "1", "3", "04"),
    ("Аптечный пункт", "B", "2", "1", "05"),
    ("Карантинная зона", "C", "1", "1", "01"),
    ("Резервный стеллаж", "A", "3", "4", "12"),
    ("Выдаточный пост", "D", "1", "1", "02"),
]

USERS = [
    ("admin", "Администратор системы", "admin"),
    ("ivanov", "Иванов И.И.", "storekeeper"),
    ("smirnova", "Смирнова А.В.", "storekeeper"),
]

STOCK_ITEMS = [
    (1, 1, 85),
    (1, 3, 20),
    (2, 1, 45),
    (2, 5, 18),
    (3, 1, 30),
    (4, 3, 9),
    (5, 3, 34),
    (6, 1, 160),
    (6, 6, 40),
    (7, 2, 12),
    (8, 1, 70),
    (9, 2, 14),
    (10, 6, 18),
]


def seed_database() -> None:
    """Пересоздаёт схему и загружает начальные справочники и остатки.

    Внимание: выполняет TRUNCATE с CASCADE и сбрасывает идентификаторы.
    """
    init_schema()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                TRUNCATE stock, operation_log, product, location, app_user, supplier
                RESTART IDENTITY CASCADE;
                """
            )
            cur.executemany(
                "INSERT INTO supplier (name, inn, phone) VALUES (%s, %s, %s)",
                SUPPLIERS,
            )
            cur.executemany(
                """
                INSERT INTO product (name, sku, unit, category, supplier_id, price, min_stock)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                PRODUCTS,
            )
            cur.executemany(
                "INSERT INTO location (name, zone, rack, shelf, cell) VALUES (%s, %s, %s, %s, %s)",
                LOCATIONS,
            )
            cur.executemany(
                "INSERT INTO app_user (login, full_name, role) VALUES (%s, %s, %s)",
                USERS,
            )
            cur.executemany(
                "INSERT INTO stock (product_id, location_id, quantity) VALUES (%s, %s, %s)",
                STOCK_ITEMS,
            )
        conn.commit()


if __name__ == "__main__":
    try:
        seed_database()
        print("Тестовые данные загружены.")
    except Exception as exc:
        print(f"Ошибка: {exc}")
