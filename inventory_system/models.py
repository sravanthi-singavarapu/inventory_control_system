"""Domain models and enums for the Inventory & Stock Control System."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class MovementType(str, Enum):
    """Supported stock movement directions."""

    IN = "IN"
    OUT = "OUT"

    @classmethod
    def parse(cls, value: str) -> "MovementType":
        """Parse common movement type strings into a MovementType enum."""
        normalized = (value or "").strip().upper()
        aliases = {
            "IN": cls.IN,
            "RECEIVE": cls.IN,
            "RECEIVED": cls.IN,
            "STOCK_IN": cls.IN,
            "OUT": cls.OUT,
            "ISSUE": cls.OUT,
            "ISSUED": cls.OUT,
            "SALE": cls.OUT,
            "SOLD": cls.OUT,
            "STOCK_OUT": cls.OUT,
        }
        if normalized not in aliases:
            raise ValueError(
                f"Invalid movement type '{value}'. Expected 'IN' (received) or 'OUT' (issued)."
            )
        return aliases[normalized]


class UserRole(str, Enum):
    """Role-based access levels."""

    ADMIN = "ADMIN"
    STAFF = "STAFF"

    @classmethod
    def parse(cls, value: str) -> "UserRole":
        """Parse role string case-insensitively."""
        normalized = (value or "").strip().upper()
        try:
            return cls(normalized)
        except ValueError as exc:
            raise ValueError(
                f"Invalid user role '{value}'. Expected 'ADMIN' or 'STAFF'."
            ) from exc


@dataclass(frozen=True)
class User:
    """System user account with role permissions."""

    id: int
    username: str
    full_name: str
    role: UserRole
    is_active: bool = True
    created_at: str = ""


@dataclass(frozen=True)
class Product:
    """Product catalogue item with computed current stock balance."""

    id: int
    sku: str
    name: str
    category: str
    unit_price: float
    reorder_level: int
    is_active: bool
    current_stock: int = 0
    created_at: str = ""
    updated_at: str = ""

    @property
    def is_low_stock(self) -> bool:
        """Return True when an active product is at or below its reorder level."""
        return self.is_active and self.current_stock <= self.reorder_level

    @property
    def stock_status(self) -> str:
        """Human-readable inventory health status."""
        if not self.is_active:
            return "INACTIVE"
        if self.current_stock == 0:
            return "OUT OF STOCK"
        if self.current_stock <= self.reorder_level:
            return "LOW STOCK"
        return "OK"

    @property
    def stock_value(self) -> float:
        """Total valuation of current stock at unit price."""
        return round(self.unit_price * self.current_stock, 2)


@dataclass(frozen=True)
class StockMovement:
    """Immutable stock movement ledger entry."""

    id: int
    product_id: int
    sku: str
    product_name: str
    movement_type: MovementType
    quantity: int
    movement_at: str
    reference: str
    performed_by: str
    created_at: str = ""
    is_adjustment: bool = False
    related_movement_id: Optional[int] = None


@dataclass(frozen=True)
class DailyProductSummary:
    """Per-product daily aggregate of received and issued quantities."""

    sku: str
    product_name: str
    total_in: int
    total_out: int
    net_change: int
    transaction_count: int


@dataclass(frozen=True)
class DailyMovementSummary:
    """Daily stock movement totals and item breakdown."""

    summary_date: str
    total_received: int
    total_issued: int
    net_change: int
    transaction_count: int
    items: tuple[DailyProductSummary, ...]
    movements: tuple[StockMovement, ...]


@dataclass(frozen=True)
class ReorderSuggestion:
    """Data-driven reorder recommendation based on average weekly sales."""

    sku: str
    product_name: str
    category: str
    current_stock: int
    reorder_level: int
    total_sold_in_window: int
    lookback_days: int
    avg_weekly_sales: float
    target_stock_level: int
    suggested_order_qty: int
    estimated_order_cost: Optional[float]
