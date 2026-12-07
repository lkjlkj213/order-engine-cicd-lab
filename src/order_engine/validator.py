"""Input validation helpers for customer emails, promo codes, and orders."""

import re

from order_engine.models import CartItem

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

PROMO_RATES: dict[str, float] = {
    "WELCOME10": 0.10,
    "BULK15": 0.15,
    "VIP20": 0.20,
}


def validate_email(email: str) -> str:
    """Validate and normalize a customer email address."""
    if not isinstance(email, str) or not email.strip():
        raise ValueError("Customer email must be a non-empty string.")
    normalized = email.strip().lower()
    if not EMAIL_PATTERN.match(normalized):
        raise ValueError(f"Invalid email format: {email!r}")
    return normalized


def validate_promo_code(code: str | None) -> str | None:
    """Validate an optional promotional code and return its normalized uppercase form."""
    if code is None:
        return None
    if not isinstance(code, str) or not code.strip():
        raise ValueError("Promo code cannot be blank.")
    normalized = code.strip().upper()
    if normalized not in PROMO_RATES:
        raise ValueError(f"Unknown promo code: {normalized!r}")
    return normalized


def validate_order_request(
    customer_email: str,
    items: list[CartItem],
) -> tuple[str, list[CartItem]]:
    """Validate customer email and cart items before pricing or checkout."""
    normalized_email = validate_email(customer_email)
    if not items:
        raise ValueError("Order must contain at least one item.")
    for item in items:
        if not item.sku.strip():
            raise ValueError("Cart item SKU must not be empty.")
        if item.unit_price <= 0:
            raise ValueError(f"Unit price must be positive for SKU {item.sku!r}.")
        if item.quantity <= 0:
            raise ValueError(f"Quantity must be positive for SKU {item.sku!r}.")
    return normalized_email, items
