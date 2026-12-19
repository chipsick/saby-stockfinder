from decimal import Decimal
import pytest
from services.validators import parse_price, validate_positive_id, validate_qty

def test_validate_positive_id_ok():
    assert validate_positive_id(5) == 5

@pytest.mark.parametrize("bad", [0, -1, True, False, "1"])
def test_validate_positive_id_invalid(bad):
    with pytest.raises(ValueError):
        validate_positive_id(bad)

def test_validate_qty_ok():
    assert validate_qty(10) == 10

@pytest.mark.parametrize("bad", [0, -3, True, "5"])
def test_validate_qty_invalid(bad):
    with pytest.raises(ValueError):
        validate_qty(bad)

def test_parse_price_comma_and_dot():
    assert parse_price("150,50") == Decimal("150.50")
    assert parse_price("0") == Decimal("0")

def test_parse_price_negative_raises():
    with pytest.raises(ValueError):
        parse_price("-10")
