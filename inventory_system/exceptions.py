"""Custom domain exceptions for the Inventory & Stock Control System."""


class InventoryError(Exception):
    """Base exception for all inventory domain errors."""


class ValidationError(InventoryError):
    """Raised when input values violate business validation rules."""


class DuplicateSKUError(InventoryError):
    """Raised when attempting to create or rename a product with an existing SKU."""


class ProductNotFoundError(InventoryError):
    """Raised when a requested product cannot be found."""


class InactiveProductError(InventoryError):
    """Raised when attempting stock movements on a deactivated product."""


class InsufficientStockError(InventoryError):
    """Raised when issuing stock would reduce available stock below zero."""


class PermissionDeniedError(InventoryError):
    """Raised when a user role lacks permission for an action."""


class DatabaseError(InventoryError):
    """Raised when an unexpected database failure occurs."""
