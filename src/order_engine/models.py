"""Domain data models for the Order Engine service."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Product:
    """Represents a catalog product with inventory stock."""

    sku: str
    name: str
    price: float
    stock: int


@dataclass(frozen=True)
class CartItem:
    """Represents a single line item in a customer's shopping cart."""

    sku: str
    unit_price: float
    quantity: int


@dataclass(frozen=True)
class OrderSummary:
    """Represents the complete financial breakdown of a validated order."""

    subtotal: float
    discount_amount: float
    discounted_subtotal: float
    tax_amount: float
    shipping_cost: float
    total: float
