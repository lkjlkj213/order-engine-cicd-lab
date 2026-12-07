"""Pricing, discount, tax, and shipping calculation logic."""

from order_engine.models import CartItem, OrderSummary
from order_engine.validator import PROMO_RATES, validate_promo_code

FREE_SHIPPING_THRESHOLD = 500.0
STANDARD_SHIPPING_FEE = 15.0
EXPRESS_SHIPPING_FEE = 30.0
EXPRESS_DISCOUNTED_FEE = 15.0


def calculate_line_total(unit_price: float, quantity: int) -> float:
    """Calculate total cost for a single cart item line."""
    if unit_price <= 0:
        raise ValueError("Unit price must be greater than zero.")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    return round(unit_price * quantity, 2)


def apply_discount(subtotal: float, promo_code: str | None = None) -> tuple[float, float]:
    """Apply an optional promo code to the subtotal.

    Returns a tuple of (discounted_subtotal, discount_amount).
    """
    if subtotal < 0:
        raise ValueError("Subtotal cannot be negative.")
    normalized_code = validate_promo_code(promo_code)
    if normalized_code is None:
        rounded_sub = round(subtotal, 2)
        return rounded_sub, 0.0

    rate = PROMO_RATES[normalized_code]
    discount_amount = round(subtotal * rate, 2)
    discounted_subtotal = round(subtotal - discount_amount, 2)
    return discounted_subtotal, discount_amount


def calculate_tax(amount: float, tax_rate: float = 0.12) -> float:
    """Calculate sales/VAT tax for a non-negative taxable amount."""
    if amount < 0:
        raise ValueError("Taxable amount cannot be negative.")
    if not 0.0 <= tax_rate <= 1.0:
        raise ValueError("Tax rate must be between 0.0 and 1.0.")
    return round(amount * tax_rate, 2)


def calculate_shipping(subtotal: float, express: bool = False) -> float:
    """Calculate shipping cost with free standard delivery at or above threshold."""
    if subtotal <= 0:
        raise ValueError("Subtotal must be positive to calculate shipping.")
    if subtotal >= FREE_SHIPPING_THRESHOLD:
        return EXPRESS_DISCOUNTED_FEE if express else 0.0
    return EXPRESS_SHIPPING_FEE if express else STANDARD_SHIPPING_FEE


def calculate_order_summary(
    items: list[CartItem],
    promo_code: str | None = None,
    express: bool = False,
    tax_rate: float = 0.12,
) -> OrderSummary:
    """Compute full order breakdown from cart items, promo code, shipping, and tax."""
    if not items:
        raise ValueError("Cannot calculate order summary for an empty cart.")

    subtotal = round(
        sum(calculate_line_total(item.unit_price, item.quantity) for item in items),
        2,
    )
    discounted_subtotal, discount_amount = apply_discount(subtotal, promo_code)
    tax_amount = calculate_tax(discounted_subtotal, tax_rate=tax_rate)
    shipping_cost = calculate_shipping(discounted_subtotal, express=express)
    total = round(discounted_subtotal + tax_amount + shipping_cost, 2)

    return OrderSummary(
        subtotal=subtotal,
        discount_amount=discount_amount,
        discounted_subtotal=discounted_subtotal,
        tax_amount=tax_amount,
        shipping_cost=shipping_cost,
        total=total,
    )
