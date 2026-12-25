"""Business logic and transaction-safe inventory service layer."""

from __future__ import annotations

import csv
from datetime import date, datetime, timedelta
import math
from pathlib import Path
from typing import Optional

from inventory_system.database import DEFAULT_DB_PATH, DEFAULT_SCHEMA_PATH, DatabaseManager
from inventory_system.exceptions import (
    InactiveProductError,
    InsufficientStockError,
    PermissionDeniedError,
    ProductNotFoundError,
    ValidationError,
)
from inventory_system.models import (
    DailyMovementSummary,
    MovementType,
    Product,
    ReorderSuggestion,
    StockMovement,
    User,
    UserRole,
)
from inventory_system.repository import InventoryRepository
from inventory_system.validators import (
    normalize_timestamp,
    validate_date_str,
    validate_non_blank,
    validate_non_negative_int,
    validate_non_zero_int,
    validate_positive_price,
    validate_positive_quantity,
    validate_reorder_level,
    validate_sku,
)


class InventoryService:
    """Coordinates product catalog, stock ledger, role permissions, and reporting."""

    CSV_HEADERS = (
        "SKU",
        "Name",
        "Category",
        "Unit Price",
        "Current Stock",
        "Reorder Level",
        "Stock Value",
        "Status",
        "Active",
    )

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        schema_path: str | Path = DEFAULT_SCHEMA_PATH,
        auto_init: bool = True,
        default_actor: str = "admin",
    ) -> None:
        self.db = DatabaseManager(db_path=db_path, schema_path=schema_path)
        self.repo = InventoryRepository()
        self.active_username = default_actor
        if auto_init:
            self.db.initialize(seed_default_users=True)

    # ---- User & Role Management ----

    def switch_user(self, username: str) -> User:
        """Switch the active CLI/session user after verifying they exist and are active."""
        cleaned = validate_non_blank(username, "Username", max_length=64)
        with self.db.read_connection() as conn:
            user = self.repo.get_user_by_username(conn, cleaned)
        if user is None or not user.is_active:
            raise PermissionDeniedError(f"User '{cleaned}' is not registered or inactive.")
        self.active_username = user.username
        return user

    def get_active_user(self) -> User:
        """Return the currently active session user."""
        with self.db.read_connection() as conn:
            user = self.repo.get_user_by_username(conn, self.active_username)
        if user is None or not user.is_active:
            raise PermissionDeniedError(
                f"Active user '{self.active_username}' is not registered or inactive."
            )
        return user

    def list_users(self) -> list[User]:
        """List all registered users."""
        with self.db.read_connection() as conn:
            return self.repo.list_users(conn)

    def create_user(
        self,
        username: str,
        full_name: str,
        role: UserRole | str,
        actor: Optional[str] = None,
    ) -> User:
        """Create a new Admin or Staff user (Admin role required)."""
        cleaned_username = validate_sku(username)
        cleaned_name = validate_non_blank(full_name, "Full name", max_length=120)
        parsed_role = role if isinstance(role, UserRole) else UserRole.parse(str(role))

        with self.db.transaction() as conn:
            self._require_role(conn, actor, allowed_roles=(UserRole.ADMIN,))
            if self.repo.get_user_by_username(conn, cleaned_username) is not None:
                raise ValidationError(f"User '{cleaned_username}' already exists.")
            return self.repo.create_user(conn, cleaned_username, cleaned_name, parsed_role)

    def _resolve_actor(self, conn, actor: Optional[str]) -> User:
        target = self.active_username if actor is None else validate_non_blank(actor, "Actor", 64)
        user = self.repo.get_user_by_username(conn, target)
        if user is None or not user.is_active:
            raise PermissionDeniedError(f"User '{target}' does not exist or is inactive.")
        return user

    def _require_role(
        self, conn, actor: Optional[str], allowed_roles: tuple[UserRole, ...]
    ) -> User:
        user = self._resolve_actor(conn, actor)
        if user.role not in allowed_roles:
            allowed_names = ", ".join(r.value for r in allowed_roles)
            raise PermissionDeniedError(
                f"User '{user.username}' ({user.role.value}) lacks permission. Required role: {allowed_names}."
            )
        return user

    # ---- Product Catalog Operations ----

    def add_product(
        self,
        sku: str,
        name: str,
        category: str,
        unit_price: float,
        reorder_level: int = 0,
        initial_stock: int = 0,
        actor: Optional[str] = None,
    ) -> Product:
        """Add a new product (Admin only), optionally recording opening stock."""
        cleaned_sku = validate_sku(sku)
        cleaned_name = validate_non_blank(name, "Product name", max_length=150)
        cleaned_category = validate_non_blank(category, "Category", max_length=100)
        cleaned_price = validate_positive_price(unit_price)
        cleaned_reorder = validate_reorder_level(reorder_level)
        cleaned_initial = validate_non_negative_int(initial_stock, "Initial stock")

        now_iso = normalize_timestamp()
        with self.db.transaction() as conn:
            user = self._require_role(conn, actor, allowed_roles=(UserRole.ADMIN,))
            product = self.repo.create_product(
                conn=conn,
                sku=cleaned_sku,
                name=cleaned_name,
                category=cleaned_category,
                unit_price=cleaned_price,
                reorder_level=cleaned_reorder,
                timestamp=now_iso,
            )
            if cleaned_initial > 0:
                self.repo.record_movement(
                    conn=conn,
                    product_id=product.id,
                    movement_type=MovementType.IN,
                    quantity=cleaned_initial,
                    movement_at=now_iso,
                    reference="Opening stock on product creation",
                    performed_by=user.username,
                    created_at=now_iso,
                )
                refreshed = self.repo.get_product_by_id(conn, product.id)
                if refreshed is not None:
                    return refreshed
            return product

    def update_product(
        self,
        sku: str,
        *,
        new_sku: Optional[str] = None,
        name: Optional[str] = None,
        category: Optional[str] = None,
        unit_price: Optional[float] = None,
        reorder_level: Optional[int] = None,
        actor: Optional[str] = None,
    ) -> Product:
        """Edit product metadata (Admin only)."""
        lookup_sku = validate_sku(sku)
        now_iso = normalize_timestamp()

        with self.db.transaction() as conn:
            self._require_role(conn, actor, allowed_roles=(UserRole.ADMIN,))
            existing = self.repo.get_product_by_sku(conn, lookup_sku)
            if existing is None:
                raise ProductNotFoundError(f"Product with SKU '{lookup_sku}' was not found.")

            updated_sku = existing.sku if new_sku is None else validate_sku(new_sku)
            updated_name = (
                existing.name
                if name is None
                else validate_non_blank(name, "Product name", max_length=150)
            )
            updated_category = (
                existing.category
                if category is None
                else validate_non_blank(category, "Category", max_length=100)
            )
            updated_price = (
                existing.unit_price if unit_price is None else validate_positive_price(unit_price)
            )
            updated_reorder = (
                existing.reorder_level
                if reorder_level is None
                else validate_reorder_level(reorder_level)
            )

            return self.repo.update_product(
                conn=conn,
                product_id=existing.id,
                sku=updated_sku,
                name=updated_name,
                category=updated_category,
                unit_price=updated_price,
                reorder_level=updated_reorder,
                timestamp=now_iso,
            )

    def deactivate_product(self, sku: str, actor: Optional[str] = None) -> Product:
        """Soft-deactivate a product while preserving full stock movement history (Admin only)."""
        cleaned_sku = validate_sku(sku)
        now_iso = normalize_timestamp()
        with self.db.transaction() as conn:
            self._require_role(conn, actor, allowed_roles=(UserRole.ADMIN,))
            product = self.repo.get_product_by_sku(conn, cleaned_sku)
            if product is None:
                raise ProductNotFoundError(f"Product with SKU '{cleaned_sku}' was not found.")
            return self.repo.set_product_active(conn, product.id, False, now_iso)

    def reactivate_product(self, sku: str, actor: Optional[str] = None) -> Product:
        """Reactivate a previously deactivated product (Admin only)."""
        cleaned_sku = validate_sku(sku)
        now_iso = normalize_timestamp()
        with self.db.transaction() as conn:
            self._require_role(conn, actor, allowed_roles=(UserRole.ADMIN,))
            product = self.repo.get_product_by_sku(conn, cleaned_sku)
            if product is None:
                raise ProductNotFoundError(f"Product with SKU '{cleaned_sku}' was not found.")
            return self.repo.set_product_active(conn, product.id, True, now_iso)

    def get_product(self, sku: str) -> Product:
        """Retrieve a single product and its current stock by SKU."""
        cleaned_sku = validate_sku(sku)
        with self.db.read_connection() as conn:
            product = self.repo.get_product_by_sku(conn, cleaned_sku)
        if product is None:
            raise ProductNotFoundError(f"Product with SKU '{cleaned_sku}' was not found.")
        return product

    def list_products(self, include_inactive: bool = False) -> list[Product]:
        """List all products (active only by default)."""
        with self.db.read_connection() as conn:
            return self.repo.list_products(conn, include_inactive=include_inactive)

    def search_products(self, query: str, include_inactive: bool = False) -> list[Product]:
        """Search products by partial SKU, name, or category."""
        cleaned = (query or "").strip()
        with self.db.read_connection() as conn:
            if not cleaned:
                return self.repo.list_products(conn, include_inactive=include_inactive)
            return self.repo.search_products(conn, cleaned, include_inactive=include_inactive)

    # ---- Stock Movements & Transaction Safety ----

    def receive_stock(
        self,
        sku: str,
        quantity: int,
        reference: str,
        movement_at: Optional[datetime | str] = None,
        actor: Optional[str] = None,
    ) -> StockMovement:
        """Record an incoming stock receipt (Admin or Staff)."""
        return self._record_stock_movement(
            sku=sku,
            movement_type=MovementType.IN,
            quantity=quantity,
            reference=reference,
            movement_at=movement_at,
            actor=actor,
        )

    def issue_stock(
        self,
        sku: str,
        quantity: int,
        reference: str,
        movement_at: Optional[datetime | str] = None,
        actor: Optional[str] = None,
    ) -> StockMovement:
        """Record outgoing stock while blocking negative balances atomically (Admin or Staff)."""
        return self._record_stock_movement(
            sku=sku,
            movement_type=MovementType.OUT,
            quantity=quantity,
            reference=reference,
            movement_at=movement_at,
            actor=actor,
        )

    def _record_stock_movement(
        self,
        sku: str,
        movement_type: MovementType,
        quantity: int,
        reference: str,
        movement_at: Optional[datetime | str],
        actor: Optional[str],
    ) -> StockMovement:
        cleaned_sku = validate_sku(sku)
        cleaned_qty = validate_positive_quantity(quantity, "Quantity")
        cleaned_ref = validate_non_blank(reference, "Reference/reason", max_length=250)
        movement_iso = normalize_timestamp(movement_at)
        created_iso = normalize_timestamp()

        with self.db.transaction() as conn:
            user = self._require_role(
                conn, actor, allowed_roles=(UserRole.ADMIN, UserRole.STAFF)
            )
            product = self.repo.get_product_by_sku(conn, cleaned_sku)
            if product is None:
                raise ProductNotFoundError(f"Product with SKU '{cleaned_sku}' was not found.")
            if not product.is_active:
                raise InactiveProductError(
                    f"Product '{product.sku}' is deactivated. Reactivate it before recording stock movements."
                )

            if movement_type == MovementType.OUT:
                available = self.repo.get_current_stock(conn, product.id)
                if cleaned_qty > available:
                    raise InsufficientStockError(
                        f"Cannot issue {cleaned_qty} unit(s) of '{product.sku}' ({product.name}): "
                        f"only {available} unit(s) currently available."
                    )

            return self.repo.record_movement(
                conn=conn,
                product_id=product.id,
                movement_type=movement_type,
                quantity=cleaned_qty,
                movement_at=movement_iso,
                reference=cleaned_ref,
                performed_by=user.username,
                created_at=created_iso,
            )

    def adjust_stock(
        self,
        sku: str,
        *,
        quantity_delta: Optional[int] = None,
        counted_quantity: Optional[int] = None,
        reason: str,
        related_movement_id: Optional[int] = None,
        movement_at: Optional[datetime | str] = None,
        actor: Optional[str] = None,
    ) -> StockMovement:
        """Record a traceable append-only stock adjustment without altering historical rows."""
        cleaned_sku = validate_sku(sku)
        cleaned_reason = validate_non_blank(reason, "Adjustment reason", max_length=250)
        if (quantity_delta is None) == (counted_quantity is None):
            raise ValidationError(
                "Provide either quantity_delta or counted_quantity (not both)."
            )

        cleaned_delta = (
            validate_non_zero_int(quantity_delta, "Adjustment quantity")
            if quantity_delta is not None
            else None
        )
        cleaned_counted = (
            validate_non_negative_int(counted_quantity, "Counted quantity")
            if counted_quantity is not None
            else None
        )
        cleaned_related_id = (
            validate_positive_quantity(related_movement_id, "Related movement ID")
            if related_movement_id is not None
            else None
        )
        movement_iso = normalize_timestamp(movement_at)
        created_iso = normalize_timestamp()

        with self.db.transaction() as conn:
            user = self._require_role(
                conn, actor, allowed_roles=(UserRole.ADMIN, UserRole.STAFF)
            )
            product = self.repo.get_product_by_sku(conn, cleaned_sku)
            if product is None:
                raise ProductNotFoundError(f"Product with SKU '{cleaned_sku}' was not found.")
            if not product.is_active:
                raise InactiveProductError(
                    f"Product '{product.sku}' is deactivated. Reactivate it before recording stock adjustments."
                )

            if cleaned_related_id is not None:
                related = self.repo.get_movement_by_id(conn, cleaned_related_id)
                if related is None:
                    raise ValidationError(
                        f"Referenced movement ID {cleaned_related_id} was not found."
                    )
                if related.product_id != product.id:
                    raise ValidationError(
                        f"Referenced movement ID {cleaned_related_id} belongs to '{related.sku}', not '{product.sku}'."
                    )

            available = self.repo.get_current_stock(conn, product.id)
            delta = (
                cleaned_counted - available
                if cleaned_counted is not None
                else int(cleaned_delta)  # type: ignore[arg-type]
            )
            if delta == 0:
                raise ValidationError(
                    f"Stock for '{product.sku}' is already {available}; no adjustment needed."
                )

            if delta > 0:
                movement_type = MovementType.IN
                qty = delta
            else:
                movement_type = MovementType.OUT
                qty = abs(delta)
                if qty > available:
                    raise InsufficientStockError(
                        f"Cannot adjust stock by -{qty} unit(s) for '{product.sku}' ({product.name}): "
                        f"only {available} unit(s) currently available."
                    )

            return self.repo.record_movement(
                conn=conn,
                product_id=product.id,
                movement_type=movement_type,
                quantity=qty,
                movement_at=movement_iso,
                reference=cleaned_reason,
                performed_by=user.username,
                created_at=created_iso,
                is_adjustment=True,
                related_movement_id=cleaned_related_id,
            )

    def get_stock_balance(self, sku: str) -> int:
        """Compute current stock balance directly from recorded movements."""
        product = self.get_product(sku)
        return product.current_stock

    def list_movements(
        self,
        sku: Optional[str] = None,
        movement_type: Optional[MovementType | str] = None,
        limit: Optional[int] = None,
        adjustments_only: bool = False,
    ) -> list[StockMovement]:
        """List immutable stock movement history, newest first."""
        cleaned_sku = validate_sku(sku) if sku is not None else None
        parsed_type: Optional[MovementType] = None
        if movement_type is not None:
            parsed_type = (
                movement_type
                if isinstance(movement_type, MovementType)
                else MovementType.parse(str(movement_type))
            )
        if limit is not None:
            limit = validate_positive_quantity(limit, "Limit")

        with self.db.read_connection() as conn:
            return self.repo.list_movements(
                conn,
                sku=cleaned_sku,
                movement_type=parsed_type,
                limit=limit,
                adjustments_only=adjustments_only,
            )

    # ---- Reports, Analytics & CSV Export ----

    def get_low_stock_report(self) -> list[Product]:
        """Return active products whose current stock is at or below reorder_level."""
        with self.db.read_connection() as conn:
            return self.repo.get_low_stock_products(conn)

    def get_daily_movement_summary(
        self, target_date: Optional[str] = None
    ) -> DailyMovementSummary:
        """Summarize stock movements for a given calendar day (default: today)."""
        summary_date = (
            date.today().isoformat()
            if target_date is None
            else validate_date_str(target_date)
        )
        with self.db.read_connection() as conn:
            return self.repo.get_daily_movement_summary(conn, summary_date)

    def get_reorder_suggestions(
        self,
        lookback_days: int = 28,
        target_weeks_cover: float = 2.0,
        as_of: Optional[datetime | str] = None,
        only_recommended: bool = False,
    ) -> list[ReorderSuggestion]:
        """Suggest reorder quantities based on average weekly sales and reorder levels."""
        cleaned_days = validate_positive_quantity(lookback_days, "Lookback days")
        if isinstance(target_weeks_cover, bool) or not isinstance(
            target_weeks_cover, (int, float)
        ):
            raise ValidationError("Target weeks cover must be a positive number.")
        if not math.isfinite(float(target_weeks_cover)) or float(target_weeks_cover) <= 0:
            raise ValidationError("Target weeks cover must be greater than 0.")

        as_of_iso = normalize_timestamp(as_of)
        as_of_dt = datetime.fromisoformat(as_of_iso)
        since_iso = (as_of_dt - timedelta(days=cleaned_days)).isoformat()
        weeks_in_window = cleaned_days / 7.0

        with self.db.read_connection() as conn:
            products = self.repo.list_products(conn, include_inactive=False)
            sales_map = self.repo.get_sales_totals(
                conn, since_iso=since_iso, until_iso=as_of_iso
            )

        suggestions: list[ReorderSuggestion] = []
        for product in products:
            total_sold = sales_map.get(product.id, 0)
            avg_weekly = round(total_sold / weeks_in_window, 2)
            projected_demand = math.ceil(avg_weekly * float(target_weeks_cover))
            target_level = product.reorder_level + projected_demand
            order_qty = max(0, target_level - product.current_stock)
            if only_recommended and order_qty == 0:
                continue
            suggestions.append(
                ReorderSuggestion(
                    sku=product.sku,
                    product_name=product.name,
                    category=product.category,
                    current_stock=product.current_stock,
                    reorder_level=product.reorder_level,
                    total_sold_in_window=total_sold,
                    lookback_days=cleaned_days,
                    avg_weekly_sales=avg_weekly,
                    target_stock_level=target_level,
                    suggested_order_qty=order_qty,
                    estimated_order_cost=round(order_qty * product.unit_price, 2),
                )
            )

        suggestions.sort(key=lambda s: (-s.suggested_order_qty, s.sku))
        return suggestions

    def export_stock_report_csv(
        self, output_path: str | Path, include_inactive: bool = False
    ) -> Path:
        """Export current product stock report to a UTF-8 CSV file."""
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        products = self.list_products(include_inactive=include_inactive)

        with destination.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(self.CSV_HEADERS)
            for p in products:
                writer.writerow(
                    [
                        p.sku,
                        p.name,
                        p.category,
                        f"{p.unit_price:.2f}",
                        p.current_stock,
                        p.reorder_level,
                        f"{p.stock_value:.2f}",
                        p.stock_status,
                        "Yes" if p.is_active else "No",
                    ]
                )
        return destination.resolve()

    def close(self) -> None:
        """Close any persistent database connections."""
        self.db.close()
