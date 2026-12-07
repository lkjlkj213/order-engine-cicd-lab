"""Unit tests for inventory module."""

import pytest

from order_engine.inventory import (
    InsufficientStockError,
    InventoryManager,
    ProductNotFoundError,
)


@pytest.fixture(name="manager")
def inventory_fixture() -> InventoryManager:
    """Provide a pre-populated InventoryManager for tests."""
    inv = InventoryManager()
    inv.add_product("lap-01", "Developer Laptop", 1200.0, 8)
    inv.add_product("mou-02", "Wireless Mouse", 45.0, 3)
    return inv


def test_add_and_get_product(manager: InventoryManager) -> None:
    """Added products are normalized by SKU and retrievable."""
    product = manager.get_product("lap-01")
    assert product.sku == "LAP-01"
    assert product.name == "Developer Laptop"
    assert product.stock == 8


@pytest.mark.parametrize(
    ("sku", "name", "price", "stock"),
    [
        (" ", "Item", 10.0, 1),
        ("NEW-1", " ", 10.0, 1),
        ("NEW-1", "Item", 0.0, 1),
        ("NEW-1", "Item", 10.0, -1),
        ("LAP-01", "Duplicate", 10.0, 1),
    ],
)
def test_add_product_invalid(
    manager: InventoryManager,
    sku: str,
    name: str,
    price: float,
    stock: int,
) -> None:
    """Invalid product inputs or duplicate SKUs raise ValueError."""
    with pytest.raises(ValueError):
        manager.add_product(sku, name, price, stock)


def test_get_missing_product(manager: InventoryManager) -> None:
    """Requesting an unknown SKU raises ProductNotFoundError."""
    with pytest.raises(ProductNotFoundError):
        manager.get_product("UNKNOWN-99")


def test_reserve_and_release_stock(manager: InventoryManager) -> None:
    """Reserving decrements stock and releasing restores it."""
    reserved = manager.reserve_stock("LAP-01", 3)
    assert reserved.stock == 5
    released = manager.release_stock("LAP-01", 2)
    assert released.stock == 7


def test_reserve_stock_errors(manager: InventoryManager) -> None:
    """Over-reserving or using non-positive quantities raises appropriate errors."""
    with pytest.raises(ValueError):
        manager.reserve_stock("LAP-01", 0)
    with pytest.raises(ValueError):
        manager.release_stock("LAP-01", 0)
    with pytest.raises(InsufficientStockError):
        manager.reserve_stock("MOU-02", 10)


def test_low_stock_and_total_value(manager: InventoryManager) -> None:
    """Low stock query and inventory valuation reflect current catalog state."""
    low = manager.low_stock_items(threshold=5)
    assert [item.sku for item in low] == ["MOU-02"]
    assert manager.total_inventory_value() == round(1200.0 * 8 + 45.0 * 3, 2)
    with pytest.raises(ValueError):
        manager.low_stock_items(threshold=-1)
