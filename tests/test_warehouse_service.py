from decimal import Decimal
from unittest.mock import MagicMock
import pytest

from services.warehouse_service import WarehouseService


def test_add_product_success_delegates_to_repo():
    products = MagicMock()
    products.exists_sku.return_value = False
    products.create.return_value = 42
    svc = WarehouseService(products=products)

    pid = svc.add_product("Бинт", "SKU-011", price="45.50")

    assert pid == 42
    products.create.assert_called_once_with(
        "Бинт", "SKU-011", "шт", None, None, Decimal("45.50"), 10
    )


def test_add_product_rejects_duplicate_sku():
    products = MagicMock()
    products.exists_sku.return_value = True
    svc = WarehouseService(products=products)

    with pytest.raises(ValueError, match="уже существует"):
        svc.add_product("Бинт", "SKU-001", price="10.00")


def test_add_stock_delegates_to_repo():
    stock = MagicMock()
    stock.add_stock.return_value = 25
    svc = WarehouseService(stock=stock, default_user_id=1)

    assert svc.add_stock(2, 1, 25) == 25
    stock.add_stock.assert_called_once_with(2, 1, 25, 1)


def test_remove_stock_delegates_to_repo():
    stock = MagicMock()
    stock.remove_stock.return_value = 9
    svc = WarehouseService(stock=stock, default_user_id=2)

    assert svc.remove_stock(1, 3, 1) == 9
    stock.remove_stock.assert_called_once_with(1, 3, 1, 2)


def test_remove_stock_insufficient_raises():
    stock = MagicMock()
    stock.remove_stock.side_effect = ValueError("Недостаточно остатка в месте")
    svc = WarehouseService(stock=stock)

    with pytest.raises(ValueError, match="Недостаточно остатка"):
        svc.remove_stock(1, 3, 999)


def test_get_analytics_summary_combines_data():
    stock = MagicMock()
    stock.get_summary_counts.return_value = (10, 6, 500)
    stock.get_total_value.return_value = Decimal("12345.00")
    stock.get_low_stock.return_value = []
    svc = WarehouseService(stock=stock)

    summary = svc.get_analytics_summary()

    assert summary["total_value"] == Decimal("12345.00")
    assert summary["total_units"] == 500
