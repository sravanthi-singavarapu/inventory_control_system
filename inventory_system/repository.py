"""SQLite repository layer with parameterized queries and ledger integrity."""

from __future__ import annotations

import sqlite3
from typing import Optional

from inventory_system.exceptions import DatabaseError, DuplicateSKUError
from inventory_system.models import (
    DailyMovementSummary,
    DailyProductSummary,
    MovementType,
    Product,
    StockMovement,
    User,
    UserRole,
)


_MOVEMENT_SELECT = """
    SELECT
        m.id,
        m.product_id,
        p.sku,
        p.name AS product_name,
        m.movement_type,
        m.quantity,
        m.movement_at,
        m.reference,
        m.performed_by,
        m.created_at,
        m.is_adjustment,
        m.related_movement_id
    FROM stock_movements m
    JOIN products p ON p.id = m.product_id
"""


def _escape_like(value: str) -> str:
    """Escape SQL LIKE wildcards so user queries match literal characters."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class InventoryRepository:
    """Encapsulates all SQL persistence operations for products, movements, and users."""

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=int(row["id"]),
            username=str(row["username"]),
            full_name=str(row["full_name"]),
            role=UserRole(str(row["role"])),
            is_active=bool(row["is_active"]),
            created_at=str(row["created_at"]),
        )

    @staticmethod
    def _row_to_product(row: sqlite3.Row) -> Product:
        return Product(
            id=int(row["id"]),
            sku=str(row["sku"]),
            name=str(row["name"]),
            category=str(row["category"]),
            unit_price=float(row["unit_price"]),
            reorder_level=int(row["reorder_level"]),
            is_active=bool(row["is_active"]),
            current_stock=int(row["current_stock"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @staticmethod
    def _row_to_movement(row: sqlite3.Row) -> StockMovement:
        return StockMovement(
            id=int(row["id"]),
            product_id=int(row["product_id"]),
            sku=str(row["sku"]),
            product_name=str(row["product_name"]),
            movement_type=MovementType(str(row["movement_type"])),
            quantity=int(row["quantity"]),
            movement_at=str(row["movement_at"]),
            reference=str(row["reference"]),
            performed_by=str(row["performed_by"]),
            created_at=str(row["created_at"]),
            is_adjustment=bool(row["is_adjustment"]),
            related_movement_id=(
                int(row["related_movement_id"])
                if row["related_movement_id"] is not None
                else None
            ),
        )

    # ---- User queries ----

    def get_user_by_username(self, conn: sqlite3.Connection, username: str) -> Optional[User]:
        row = conn.execute(
            "SELECT id, username, full_name, role, is_active, created_at FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def create_user(
        self, conn: sqlite3.Connection, username: str, full_name: str, role: UserRole
    ) -> User:
        try:
            cursor = conn.execute(
                """
                INSERT INTO users (username, full_name, role, is_active)
                VALUES (?, ?, ?, 1)
                """,
                (username, full_name, role.value),
            )
        except sqlite3.IntegrityError as exc:
            raise DatabaseError(f"User '{username}' already exists or is invalid.") from exc
        user = self.get_user_by_id(conn, int(cursor.lastrowid))
        if user is None:
            raise DatabaseError("Failed to retrieve newly created user.")
        return user

    def get_user_by_id(self, conn: sqlite3.Connection, user_id: int) -> Optional[User]:
        row = conn.execute(
            "SELECT id, username, full_name, role, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return self._row_to_user(row) if row else None

    def list_users(self, conn: sqlite3.Connection) -> list[User]:
        rows = conn.execute(
            "SELECT id, username, full_name, role, is_active, created_at FROM users ORDER BY username ASC"
        ).fetchall()
        return [self._row_to_user(row) for row in rows]

    # ---- Product queries ----

    def create_product(
        self,
        conn: sqlite3.Connection,
        sku: str,
        name: str,
        category: str,
        unit_price: float,
        reorder_level: int,
        timestamp: str,
    ) -> Product:
        try:
            cursor = conn.execute(
                """
                INSERT INTO products (sku, name, category, unit_price, reorder_level, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (sku, name, category, unit_price, reorder_level, timestamp, timestamp),
            )
        except sqlite3.IntegrityError as exc:
            if "UNIQUE" in str(exc).upper() or "products.sku" in str(exc):
                raise DuplicateSKUError(f"A product with SKU '{sku}' already exists.") from exc
            raise DatabaseError(f"Unable to create product: {exc}") from exc

        product = self.get_product_by_id(conn, int(cursor.lastrowid))
        if product is None:
            raise DatabaseError("Failed to load created product.")
        return product

    def get_product_by_id(self, conn: sqlite3.Connection, product_id: int) -> Optional[Product]:
        row = conn.execute(
            "SELECT * FROM v_product_stock WHERE id = ?",
            (product_id,),
        ).fetchone()
        return self._row_to_product(row) if row else None

    def get_product_by_sku(self, conn: sqlite3.Connection, sku: str) -> Optional[Product]:
        row = conn.execute(
            "SELECT * FROM v_product_stock WHERE sku = ?",
            (sku,),
        ).fetchone()
        return self._row_to_product(row) if row else None

    def update_product(
        self,
        conn: sqlite3.Connection,
        product_id: int,
        sku: str,
        name: str,
        category: str,
        unit_price: float,
        reorder_level: int,
        timestamp: str,
    ) -> Product:
        try:
            conn.execute(
                """
                UPDATE products
                SET sku = ?, name = ?, category = ?, unit_price = ?, reorder_level = ?, updated_at = ?
                WHERE id = ?
                """,
                (sku, name, category, unit_price, reorder_level, timestamp, product_id),
            )
        except sqlite3.IntegrityError as exc:
            if "UNIQUE" in str(exc).upper() or "products.sku" in str(exc):
                raise DuplicateSKUError(f"Cannot update: SKU '{sku}' is already used by another product.") from exc
            raise DatabaseError(f"Unable to update product: {exc}") from exc

        product = self.get_product_by_id(conn, product_id)
        if product is None:
            raise DatabaseError(f"Product with id={product_id} vanished after update.")
        return product

    def set_product_active(
        self, conn: sqlite3.Connection, product_id: int, is_active: bool, timestamp: str
    ) -> Product:
        conn.execute(
            "UPDATE products SET is_active = ?, updated_at = ? WHERE id = ?",
            (1 if is_active else 0, timestamp, product_id),
        )
        product = self.get_product_by_id(conn, product_id)
        if product is None:
            raise DatabaseError(f"Product with id={product_id} not found.")
        return product

    def list_products(
        self, conn: sqlite3.Connection, include_inactive: bool = False
    ) -> list[Product]:
        if include_inactive:
            rows = conn.execute(
                "SELECT * FROM v_product_stock ORDER BY is_active DESC, sku ASC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM v_product_stock WHERE is_active = 1 ORDER BY sku ASC"
            ).fetchall()
        return [self._row_to_product(row) for row in rows]

    def search_products(
        self, conn: sqlite3.Connection, query: str, include_inactive: bool = False
    ) -> list[Product]:
        pattern = f"%{_escape_like(query)}%"
        active_clause = "" if include_inactive else "AND is_active = 1"
        rows = conn.execute(
            f"""
            SELECT * FROM v_product_stock
            WHERE (sku LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\')
            {active_clause}
            ORDER BY is_active DESC, sku ASC
            """,
            (pattern, pattern, pattern),
        ).fetchall()
        return [self._row_to_product(row) for row in rows]

    def get_low_stock_products(self, conn: sqlite3.Connection) -> list[Product]:
        rows = conn.execute(
            """
            SELECT * FROM v_product_stock
            WHERE is_active = 1 AND current_stock <= reorder_level
            ORDER BY current_stock ASC, sku ASC
            """
        ).fetchall()
        return [self._row_to_product(row) for row in rows]

    # ---- Stock movement ledger queries ----

    def get_current_stock(self, conn: sqlite3.Connection, product_id: int) -> int:
        row = conn.execute(
            """
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN movement_type = 'IN' THEN quantity
                        WHEN movement_type = 'OUT' THEN -quantity
                        ELSE 0
                    END
                ),
                0
            ) AS balance
            FROM stock_movements
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchone()
        return int(row["balance"]) if row else 0

    def get_movement_by_id(
        self, conn: sqlite3.Connection, movement_id: int
    ) -> Optional[StockMovement]:
        row = conn.execute(
            f"{_MOVEMENT_SELECT} WHERE m.id = ?",
            (movement_id,),
        ).fetchone()
        return self._row_to_movement(row) if row else None

    def record_movement(
        self,
        conn: sqlite3.Connection,
        product_id: int,
        movement_type: MovementType,
        quantity: int,
        movement_at: str,
        reference: str,
        performed_by: str,
        created_at: str,
        is_adjustment: bool = False,
        related_movement_id: Optional[int] = None,
    ) -> StockMovement:
        cursor = conn.execute(
            """
            INSERT INTO stock_movements (
                product_id, movement_type, quantity, movement_at, reference,
                performed_by, is_adjustment, related_movement_id, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                product_id,
                movement_type.value,
                quantity,
                movement_at,
                reference,
                performed_by,
                1 if is_adjustment else 0,
                related_movement_id,
                created_at,
            ),
        )
        movement = self.get_movement_by_id(conn, int(cursor.lastrowid))
        if movement is None:
            raise DatabaseError("Failed to retrieve recorded stock movement.")
        return movement

    def list_movements(
        self,
        conn: sqlite3.Connection,
        sku: Optional[str] = None,
        movement_type: Optional[MovementType] = None,
        limit: Optional[int] = None,
        adjustments_only: bool = False,
    ) -> list[StockMovement]:
        conditions: list[str] = []
        params: list[object] = []

        if sku is not None:
            conditions.append("p.sku = ?")
            params.append(sku)
        if movement_type is not None:
            conditions.append("m.movement_type = ?")
            params.append(movement_type.value)
        if adjustments_only:
            conditions.append("m.is_adjustment = 1")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        limit_clause = "LIMIT ?" if limit is not None else ""
        if limit is not None:
            params.append(limit)

        rows = conn.execute(
            f"""
            {_MOVEMENT_SELECT}
            {where_clause}
            ORDER BY m.movement_at DESC, m.id DESC
            {limit_clause}
            """,
            params,
        ).fetchall()
        return [self._row_to_movement(row) for row in rows]

    def get_daily_movement_summary(
        self, conn: sqlite3.Connection, summary_date: str
    ) -> DailyMovementSummary:
        agg_rows = conn.execute(
            """
            SELECT
                p.sku,
                p.name AS product_name,
                COALESCE(SUM(CASE WHEN m.movement_type = 'IN' THEN m.quantity ELSE 0 END), 0) AS total_in,
                COALESCE(SUM(CASE WHEN m.movement_type = 'OUT' THEN m.quantity ELSE 0 END), 0) AS total_out,
                COUNT(m.id) AS transaction_count
            FROM stock_movements m
            JOIN products p ON p.id = m.product_id
            WHERE substr(m.movement_at, 1, 10) = ?
            GROUP BY p.id, p.sku, p.name
            ORDER BY p.sku ASC
            """,
            (summary_date,),
        ).fetchall()

        movement_rows = conn.execute(
            f"""
            {_MOVEMENT_SELECT}
            WHERE substr(m.movement_at, 1, 10) = ?
            ORDER BY m.movement_at ASC, m.id ASC
            """,
            (summary_date,),
        ).fetchall()

        items = tuple(
            DailyProductSummary(
                sku=str(r["sku"]),
                product_name=str(r["product_name"]),
                total_in=int(r["total_in"]),
                total_out=int(r["total_out"]),
                net_change=int(r["total_in"]) - int(r["total_out"]),
                transaction_count=int(r["transaction_count"]),
            )
            for r in agg_rows
        )
        movements = tuple(self._row_to_movement(r) for r in movement_rows)
        total_received = sum(item.total_in for item in items)
        total_issued = sum(item.total_out for item in items)
        tx_count = sum(item.transaction_count for item in items)

        return DailyMovementSummary(
            summary_date=summary_date,
            total_received=total_received,
            total_issued=total_issued,
            net_change=total_received - total_issued,
            transaction_count=tx_count,
            items=items,
            movements=movements,
        )

    def get_sales_totals(
        self,
        conn: sqlite3.Connection,
        since_iso: str,
        until_iso: Optional[str] = None,
    ) -> dict[int, int]:
        if until_iso is not None:
            rows = conn.execute(
                """
                SELECT product_id, COALESCE(SUM(quantity), 0) AS total_issued
                FROM stock_movements
                WHERE movement_type = 'OUT'
                  AND is_adjustment = 0
                  AND movement_at >= ?
                  AND movement_at <= ?
                GROUP BY product_id
                """,
                (since_iso, until_iso),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT product_id, COALESCE(SUM(quantity), 0) AS total_issued
                FROM stock_movements
                WHERE movement_type = 'OUT'
                  AND is_adjustment = 0
                  AND movement_at >= ?
                GROUP BY product_id
                """,
                (since_iso,),
            ).fetchall()
        return {int(row["product_id"]): int(row["total_issued"]) for row in rows}
