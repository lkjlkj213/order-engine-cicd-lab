"""Order Engine package for CI/CD and Continuous Testing demonstration."""

from order_engine.inventory import (
    InsufficientStockError,
    InventoryManager,
    ProductNotFoundError,
)
from order_engine.models import CartItem, OrderSummary, Product
from order_engine.pricing import (
    apply_discount,
    calculate_line_total,
    calculate_order_summary,
    calculate_shipping,
    calculate_tax,
)
from order_engine.validator import (
    PROMO_RATES,
    validate_email,
    validate_order_request,
    validate_promo_code,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "PROMO_RATES",
    "CartItem",
    "InsufficientStockError",
    "InventoryManager",
    "OrderSummary",
    "Product",
    "ProductNotFoundError",
    "apply_discount",
    "calculate_line_total",
    "calculate_order_summary",
    "calculate_shipping",
    "calculate_tax",
    "validate_email",
    "validate_order_request",
    "validate_promo_code",
]
