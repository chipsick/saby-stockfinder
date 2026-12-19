"""Функции валидации и нормализации входных данных складского сервиса."""

from decimal import Decimal


def validate_positive_id(value: int, label: str = "ID") -> int:
    """Проверяет, что идентификатор является положительным целым числом.

    Args:
        value (int): Проверяемое значение. Должно быть положительным
            целым числом (не bool).
        label (str): Подпись сущности для текста ошибки.

    Returns:
        int: Проверенное значение идентификатора.

    Raises:
        ValueError: Если значение не является положительным целым числом.
    """
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{label} должен быть больше 0")
    return value


def validate_qty(qty: int) -> int:
    """Проверяет, что количество товара — положительное целое число.

    Args:
        qty (int): Количество единиц товара. Должно быть положительным
            целым числом (не bool).

    Returns:
        int: Проверенное количество.

    Raises:
        ValueError: Если количество меньше или равно 0 либо имеет тип bool.
    """
    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
        raise ValueError("Количество должно быть больше 0")
    return qty


def parse_price(price: object) -> Decimal:
    """Преобразует входное значение цены в неотрицательный Decimal.

    Args:
        price (object): Цена в виде числа или строки (допускается запятая
            в качестве разделителя дробной части).

    Returns:
        Decimal: Нормализованная цена без отрицательных значений.

    Raises:
        ValueError: Если значение не удалось распарсить или оно меньше 0.
    """
    try:
        val = Decimal(str(price).replace(",", ".").strip())
    except Exception as exc:
        raise ValueError("Некорректная цена") from exc
    if val < 0:
        raise ValueError("Цена не может быть меньше 0")
    return val
