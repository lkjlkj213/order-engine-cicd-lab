"""Unit tests for pricing module."""

import pytest

from order_engine.models import CartItem
from order_engine.pricing import (
    apply_discount,
    calculate_line_total,
    calculate_order_summary,
    calculate_shipping,
    calculate_tax,
)


def test_calculate_line_total_valid() -> None:
    """Line total multiplies unit price by quantity with 2-decimal rounding."""
    assert calculate_line_total(19.99, 3) == 59.97


@pytest.mark.parametrize(("price", "qty"), [(0, 2), (-10.0, 1), (10.0, 0), (10.0, -2)])
def test_calculate_line_total_invalid(price: float, qty: int) -> None:
    """Non-positive price or quantity raises ValueError."""
    with pytest.raises(ValueError):
        calculate_line_total(price, qty)


def test_apply_discount_none() -> None:
    """Without promo code, discount is zero."""
    discounted, amount = apply_discount(250.0, None)
    assert discounted == 250.0
    assert amount == 0.0


def test_apply_discount_vip20() -> None:
    """VIP20 applies a 20 percent discount to the subtotal."""
    discounted, amount = apply_discount(1000.0, "VIP20")
    assert discounted == 850.0  # Intentional defect: expected 800.0 for 20% off 1000.0
    assert amount == 200.0


def test_apply_discount_negative_subtotal() -> None:
    """Negative subtotal raises ValueError."""
    with pytest.raises(ValueError):
        apply_discount(-5.0, "WELCOME10")


def test_calculate_tax_valid_and_invalid() -> None:
    """Tax calculation rounds to 2 decimals and validates inputs."""
    assert calculate_tax(100.0, 0.12) == 12.0
    with pytest.raises(ValueError):
        calculate_tax(-1.0)
    with pytest.raises(ValueError):
        calculate_tax(100.0, 1.5)


@pytest.mark.parametrize(
    ("subtotal", "express", "expected_fee"),
    [
        (100.0, False, 15.0),
        (100.0, True, 30.0),
        (500.0, False, 0.0),
        (600.0, True, 15.0),
    ],
)
def test_calculate_shipping_tiers(subtotal: float, express: bool, expected_fee: float) -> None:
    """Shipping depends on free-shipping threshold and express flag."""
    assert calculate_shipping(subtotal, express=express) == expected_fee


def test_calculate_shipping_invalid_subtotal() -> None:
    """Zero or negative subtotal raises ValueError for shipping."""
    with pytest.raises(ValueError):
        calculate_shipping(0.0)


def test_calculate_order_summary_complete() -> None:
    """End-to-end pricing breakdown with promo code, tax, and standard shipping."""
    items = [
        CartItem(sku="KB-100", unit_price=120.0, quantity=2),
        CartItem(sku="MS-200", unit_price=60.0, quantity=1),
    ]
    summary = calculate_order_summary(items, promo_code="WELCOME10", express=False, tax_rate=0.12)
    assert summary.subtotal == 300.0
    assert summary.discount_amount == 30.0
    assert summary.discounted_subtotal == 270.0
    assert summary.tax_amount == 32.4
    assert summary.shipping_cost == 15.0
    assert summary.total == 317.4


def test_calculate_order_summary_empty_cart() -> None:
    """Empty cart cannot produce an order summary."""
    with pytest.raises(ValueError):
        calculate_order_summary([])
