"""Функции валидации и нормализации входных данных складского сервиса."""

from decimal import Decimal


def validate_positive_id(value: int, label: str = "ID") -> int:
    """Проверяет, что идентификатор является положительным целым числом."""
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{label} должен быть больше 0")
    return value


def validate_qty(qty: int) -> int:
    """Проверяет, что количество товара — положительное целое число."""
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        raise ValueError("Количество должно быть больше 0")
    return qty


def parse_price(price: object) -> Decimal:
    """Преобразует цену в неотрицательный Decimal."""
    try:
        val = Decimal(str(price).replace(",", ".").strip())
    except Exception as exc:
        raise ValueError("Некорректная цена") from exc
    if val < 0:
        raise ValueError("Цена не может быть меньше 0")
    return val
