"""Inventory catalog and stock reservation management."""

from order_engine.models import Product


class ProductNotFoundError(LookupError):
    """Raised when a requested SKU is absent from the inventory catalog."""


class InsufficientStockError(ValueError):
    """Raised when requested stock quantity exceeds available units."""


class InventoryManager:
    """Manages catalog products, stock reservations, and restocking."""

    def __init__(self) -> None:
        self._catalog: dict[str, Product] = {}

    def add_product(self, sku: str, name: str, price: float, stock: int) -> Product:
        """Add or register a new product in the catalog."""
        clean_sku = sku.strip().upper()
        if not clean_sku:
            raise ValueError("SKU must not be empty.")
        if not name.strip():
            raise ValueError("Product name must not be empty.")
        if price <= 0:
            raise ValueError("Product price must be greater than zero.")
        if stock < 0:
            raise ValueError("Initial stock cannot be negative.")
        if clean_sku in self._catalog:
            raise ValueError(f"Product with SKU {clean_sku!r} already exists.")

        product = Product(sku=clean_sku, name=name.strip(), price=round(price, 2), stock=stock)
        self._catalog[clean_sku] = product
        return product

    def get_product(self, sku: str) -> Product:
        """Retrieve a product by its SKU."""
        clean_sku = sku.strip().upper()
        if clean_sku not in self._catalog:
            raise ProductNotFoundError(f"Product {clean_sku!r} not found.")
        return self._catalog[clean_sku]

    def reserve_stock(self, sku: str, quantity: int) -> Product:
        """Decrement available stock for an order reservation."""
        if quantity <= 0:
            raise ValueError("Reservation quantity must be positive.")
        product = self.get_product(sku)
        if product.stock < quantity:
            raise InsufficientStockError(
                f"Insufficient stock for {product.sku}: "
                f"requested {quantity}, available {product.stock}."
            )
        updated = Product(
            sku=product.sku,
            name=product.name,
            price=product.price,
            stock=product.stock - quantity,
        )
        self._catalog[product.sku] = updated
        return updated

    def release_stock(self, sku: str, quantity: int) -> Product:
        """Return reserved stock units back into inventory."""
        if quantity <= 0:
            raise ValueError("Release quantity must be positive.")
        product = self.get_product(sku)
        updated = Product(
            sku=product.sku,
            name=product.name,
            price=product.price,
            stock=product.stock + quantity,
        )
        self._catalog[product.sku] = updated
        return updated

    def low_stock_items(self, threshold: int = 5) -> list[Product]:
        """Return products whose stock is at or below the given threshold."""
        if threshold < 0:
            raise ValueError("Threshold cannot be negative.")
        return [product for product in self._catalog.values() if product.stock <= threshold]

    def total_inventory_value(self) -> float:
        """Compute total monetary value of all products currently in stock."""
        return round(
            sum(product.price * product.stock for product in self._catalog.values()),
            2,
        )
