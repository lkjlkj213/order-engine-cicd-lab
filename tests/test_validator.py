"""Unit tests for validator module."""

import pytest

from order_engine.models import CartItem
from order_engine.validator import (
    validate_email,
    validate_order_request,
    validate_promo_code,
)


@pytest.mark.parametrize(
    ("raw_email", "expected"),
    [
        ("User@Example.COM", "user@example.com"),
        ("  alice.smith+dev@company.org ", "alice.smith+dev@company.org"),
    ],
)
def test_validate_email_valid(raw_email: str, expected: str) -> None:
    """Valid emails should be stripped and lowercased."""
    assert validate_email(raw_email) == expected


@pytest.mark.parametrize("bad_email", ["", "   ", "not-an-email", "user@", "@domain.com", "a@b"])
def test_validate_email_invalid(bad_email: str) -> None:
    """Invalid email strings should raise ValueError."""
    with pytest.raises(ValueError):
        validate_email(bad_email)


def test_validate_promo_code_valid_and_none() -> None:
    """Valid promo codes normalize to uppercase, None remains None."""
    assert validate_promo_code(None) is None
    assert validate_promo_code(" welcome10 ") == "WELCOME10"
    assert validate_promo_code("vip20") == "VIP20"


@pytest.mark.parametrize("bad_code", ["", "   ", "FREE99", "INVALID"])
def test_validate_promo_code_invalid(bad_code: str) -> None:
    """Blank or unknown promo codes should raise ValueError."""
    with pytest.raises(ValueError):
        validate_promo_code(bad_code)


def test_validate_order_request_success() -> None:
    """Valid email and items return normalized email and items."""
    items = [CartItem(sku="LAP-01", unit_price=400.0, quantity=1)]
    email, validated_items = validate_order_request(" Buyer@Shop.KZ ", items)
    assert email == "buyer@shop.kz"
    assert validated_items == items


@pytest.mark.parametrize(
    "bad_items",
    [
        [],
        [CartItem(sku=" ", unit_price=10.0, quantity=1)],
        [CartItem(sku="SKU-1", unit_price=0.0, quantity=1)],
        [CartItem(sku="SKU-1", unit_price=10.0, quantity=0)],
    ],
)
def test_validate_order_request_invalid_items(bad_items: list[CartItem]) -> None:
    """Empty cart or invalid item attributes raise ValueError."""
    with pytest.raises(ValueError):
        validate_order_request("buyer@shop.kz", bad_items)
