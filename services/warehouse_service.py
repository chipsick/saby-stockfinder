"""Сервисный слой координации складских операций StockFinder."""

from models import LocationRepository, ProductRepository, StockRepository
from services.validators import parse_price, validate_positive_id, validate_qty


class WarehouseService:
    """Координирует бизнес-логику поверх репозиториев товаров, мест и остатков."""

    def __init__(
        self,
        products: ProductRepository | None = None,
        locations: LocationRepository | None = None,
        stock: StockRepository | None = None,
        default_user_id: int = 1,
    ) -> None:
        """Инициализирует сервис репозиториями и пользователем по умолчанию.

        Args:
            products (ProductRepository | None): Репозиторий товаров.
            locations (LocationRepository | None): Репозиторий мест хранения.
            stock (StockRepository | None): Репозиторий остатков и журнала.
            default_user_id (int): ID пользователя по умолчанию (не bool, > 0).

        Raises:
            ValueError: Если default_user_id некорректен.
        """
        self.products = products or ProductRepository()
        self.locations = locations or LocationRepository()
        self.stock = stock or StockRepository()
        self._default_user_id = validate_positive_id(default_user_id, "ID пользователя")

    @property
    def default_user_id(self) -> int:
        """Возвращает ID пользователя по умолчанию для логирования.

        Returns:
            int: Идентификатор пользователя.
        """
        return self._default_user_id

    def search_products_with_locations(self, query: str = "") -> list[dict]:
        """Ищет товары по названию или SKU без учёта регистра.

        Args:
            query (str): Строка поиска. Пустая строка возвращает все записи.

        Returns:
            list[dict]: Список строк с товаром, местом хранения и остатком.
        """
        needle = (query or "").strip().lower()
        rows = self.products.search_with_locations()
        if not needle:
            return rows
        return [
            r
            for r in rows
            if needle in (r["product_name"] or "").lower()
            or needle in (r["sku"] or "").lower()
        ]

    def get_product_locations_by_id(self, product_id: int) -> dict:
        """Возвращает расположения товара по его идентификатору.

        Args:
            product_id (int): Идентификатор товара (не bool, > 0).

        Returns:
            dict: Словарь с данными о карточке товара, местах и общем остатке.

        Raises:
            ValueError: Если ID некорректен или товар не найден.
        """
        pid = validate_positive_id(product_id, "ID товара")
        product = self.products.get_by_id(pid)
        if not product:
            raise ValueError(f"Товар с ID {pid} не найден")
        locations = self.stock.list_locations_for_product(pid)
        return {
            "product": product,
            "locations": locations,
            "total_quantity": sum(r["quantity"] for r in locations),
        }

    def list_products(self) -> list[dict]:
        """Возвращает список товаров для выпадающих списков.

        Returns:
            list[dict]: Список товаров.
        """
        return self.products.list_products()

    def list_locations(self) -> list[dict]:
        """Возвращает список мест хранения для выпадающих списков.

        Returns:
            list[dict]: Список мест хранения.
        """
        return self.locations.list_locations()

    def list_suppliers(self) -> list[dict]:
        """Возвращает список поставщиков.

        Returns:
            list[dict]: Список поставщиков.
        """
        return self.products.list_suppliers()

    def add_product(
        self,
        name: str,
        sku: str,
        unit: str = "шт",
        category: str | None = None,
        supplier_id: int | None = None,
        price: object = 0.0,
        min_stock: int = 10,
    ) -> int:
        """Добавляет новый товар после проверки SKU и параметров.

        Args:
            name (str): Название товара.
            sku (str): Уникальный артикул.
            unit (str): Единица измерения.
            category (str | None): Категория товара.
            supplier_id (int | None): ID поставщика.
            price (object): Цена за единицу.
            min_stock (int): Минимальный остаток (не bool, >= 0).

        Returns:
            int: Идентификатор созданного товара.

        Raises:
            ValueError: При некорректных данных или дубликате SKU.
        """
        p_name, p_sku = (name or "").strip(), (sku or "").strip()
        p_unit = (unit or "шт").strip() or "шт"
        p_cat = (category or "").strip() or None
        if not p_name or not p_sku:
            raise ValueError("Заполните название и SKU")
        if isinstance(min_stock, bool) or not isinstance(min_stock, int) or min_stock < 0:
            raise ValueError("Минимальный остаток не может быть меньше 0")
        p_price = parse_price(price)
        if self.products.exists_sku(p_sku):
            raise ValueError(f"SKU {p_sku} уже существует")
        return self.products.create(p_name, p_sku, p_unit, p_cat, supplier_id, p_price, min_stock)

    def add_location(
        self,
        name: str,
        zone: str = "-",
        rack: str = "-",
        shelf: str = "-",
        cell: str = "-",
    ) -> int:
        """Создаёт место хранения или возвращает ID существующего.

        Args:
            name (str): Название места хранения.
            zone (str): Зона.
            rack (str): Стеллаж.
            shelf (str): Полка.
            cell (str): Ячейка.

        Returns:
            int: Идентификатор места хранения.

        Raises:
            ValueError: Если не указано название места.
        """
        loc_name = (name or "").strip()
        if not loc_name:
            raise ValueError("Укажите название места")
        return self.locations.create_or_get(
            loc_name,
            (zone or "-").strip() or "-",
            (rack or "-").strip() or "-",
            (shelf or "-").strip() or "-",
            (cell or "-").strip() or "-",
        )

    def add_stock(self, product_id: int, location_id: int, qty: int, user_id: int | None = None) -> int:
        """Выполняет приход товара в выбранное место хранения.

        Args:
            product_id (int): ID товара (не bool, > 0).
            location_id (int): ID места хранения (не bool, > 0).
            qty (int): Количество для прихода (не bool, > 0).
            user_id (int | None): ID пользователя для журнала (не bool, > 0).

        Returns:
            int: Новый остаток в месте хранения.

        Raises:
            ValueError: При некорректных аргументах.
        """
        uid = (
            validate_positive_id(user_id, "ID пользователя")
            if user_id is not None
            else self._default_user_id
        )
        return self.stock.add_stock(
            validate_positive_id(product_id, "ID товара"),
            validate_positive_id(location_id, "ID места"),
            validate_qty(qty),
            uid,
        )

    def remove_stock(self, product_id: int, location_id: int, qty: int, user_id: int | None = None) -> int:
        """Выполняет списание товара из выбранного места хранения.

        Args:
            product_id (int): ID товара (не bool, > 0).
            location_id (int): ID места хранения (не bool, > 0).
            qty (int): Количество для списания (не bool, > 0).
            user_id (int | None): ID пользователя для журнала (не bool, > 0).

        Returns:
            int: Новый остаток в месте хранения.

        Raises:
            ValueError: При недостаточном остатке или некорректных аргументах.
        """
        uid = (
            validate_positive_id(user_id, "ID пользователя")
            if user_id is not None
            else self._default_user_id
        )
        return self.stock.remove_stock(
            validate_positive_id(product_id, "ID товара"),
            validate_positive_id(location_id, "ID места"),
            validate_qty(qty),
            uid,
        )

    def get_products_with_suppliers(self) -> list[dict]:
        """Возвращает справочник товаров с поставщиками и остатками.

        Returns:
            list[dict]: Список товаров с агрегированными данными.
        """
        return self.products.list_with_suppliers_and_totals()

    def get_analytics_summary(self) -> dict:
        """Собирает сводные показатели по складу и список дефицитных позиций.

        Returns:
            dict: Словарь с суммарной стоимостью, счётчиками и дефицитом.
        """
        products_count, locations_count, total_units = self.stock.get_summary_counts()
        return {
            "total_value": self.stock.get_total_value(),
            "products_count": products_count,
            "locations_count": locations_count,
            "total_units": total_units,
            "low_stock": self.stock.get_low_stock(),
        }

    def get_recent_operations(self, limit: int = 12) -> list[dict]:
        """Возвращает последние записи журнала операций.

        Args:
            limit (int): Максимальное число записей.

        Returns:
            list[dict]: Список записей журнала.
        """
        return self.stock.get_recent_operations(limit=limit)
