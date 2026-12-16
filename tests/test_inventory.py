"""Unit, validation, persistence, concurrency, and acceptance tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import csv
from datetime import datetime, timedelta
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest

from inventory_system import (
    DuplicateSKUError,
    InactiveProductError,
    InsufficientStockError,
    InventoryService,
    MovementType,
    PermissionDeniedError,
    ProductNotFoundError,
    UserRole,
    ValidationError,
)
from inventory_system.cli import run_cli


class InventorySystemTestCase(unittest.TestCase):
    """Tests covering all business rules, acceptance criteria, and stretch goals."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_inventory.db"
        self.service = InventoryService(db_path=self.db_path, default_actor="admin")

    def tearDown(self) -> None:
        self.service.close()
        self.temp_dir.cleanup()

    # ---- Acceptance Criteria ----

    def test_acceptance_duplicate_sku_rejected(self) -> None:
        """Adding a product twice with the same SKU (even different case) is rejected."""
        self.service.add_product("ELEC-001", "USB-C Hub", "Accessories", 24.99, 5)
        with self.assertRaises(DuplicateSKUError) as ctx:
            self.service.add_product("elec-001", "Duplicate Hub", "Accessories", 19.99, 3)

        self.assertIn("ELEC-001", str(ctx.exception).upper())
        self.assertEqual(len(self.service.list_products()), 1)

    def test_acceptance_receive_10_issue_3_leaves_7(self) -> None:
        """Receiving 10 units and issuing 3 units results in 7 units available."""
        self.service.add_product("ELEC-002", "SSD 1TB", "Storage", 89.99, 4)
        self.service.receive_stock("ELEC-002", 10, "PO-1001 Supplier receipt")
        self.service.issue_stock("ELEC-002", 3, "INV-5001 Customer sale")

        product = self.service.get_product("ELEC-002")
        self.assertEqual(product.current_stock, 7)
        self.assertEqual(self.service.get_stock_balance("ELEC-002"), 7)

        movements = self.service.list_movements(sku="ELEC-002")
        self.assertEqual(len(movements), 2)
        self.assertEqual({m.movement_type for m in movements}, {MovementType.IN, MovementType.OUT})

    def test_acceptance_oversell_blocked_and_stock_unchanged(self) -> None:
        """Attempting to issue more units than available is blocked and leaves stock unchanged."""
        self.service.add_product("ELEC-003", "Mechanical Keyboard", "Peripherals", 79.00, 3)
        self.service.receive_stock("ELEC-003", 5, "PO-1002 Opening delivery")

        with self.assertRaises(InsufficientStockError) as ctx:
            self.service.issue_stock("ELEC-003", 6, "INV-5002 Oversell attempt")

        self.assertIn("only 5", str(ctx.exception))
        self.assertEqual(self.service.get_stock_balance("ELEC-003"), 5)
        self.assertEqual(len(self.service.list_movements(sku="ELEC-003")), 1)

    def test_acceptance_low_stock_report_at_threshold(self) -> None:
        """Low-stock report includes products at or below threshold and excludes healthy/inactive ones."""
        self.service.add_product("LOW-AT", "Headphones", "Audio", 50.0, reorder_level=5)
        self.service.receive_stock("LOW-AT", 5, "PO-1")  # Exactly at threshold (5 == 5)

        self.service.add_product("LOW-UNDER", "HDMI Cable", "Cables", 12.0, reorder_level=8)
        self.service.receive_stock("LOW-UNDER", 3, "PO-2")  # Below threshold (3 < 8)

        self.service.add_product("HEALTHY", "4K Monitor", "Displays", 300.0, reorder_level=4)
        self.service.receive_stock("HEALTHY", 5, "PO-3")  # Above threshold (5 > 4)

        self.service.add_product("OLD-ITEM", "VGA Adapter", "Cables", 9.0, reorder_level=5)
        self.service.deactivate_product("OLD-ITEM")  # Inactive should not trigger alert

        low_skus = [p.sku for p in self.service.get_low_stock_report()]
        self.assertIn("LOW-AT", low_skus)
        self.assertIn("LOW-UNDER", low_skus)
        self.assertNotIn("HEALTHY", low_skus)
        self.assertNotIn("OLD-ITEM", low_skus)

    def test_acceptance_csv_export_headers_and_records(self) -> None:
        """CSV export opens cleanly and contains expected headings and stock data."""
        self.service.add_product("CSV-1", "Power Bank", "Power", 35.50, reorder_level=5)
        self.service.receive_stock("CSV-1", 8, "PO-CSV")
        self.service.issue_stock("CSV-1", 3, "INV-CSV")

        csv_path = Path(self.temp_dir.name) / "reports" / "stock.csv"
        saved_path = self.service.export_stock_report_csv(csv_path)
        self.assertTrue(saved_path.exists())

        with saved_path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(tuple(reader.fieldnames or ()), InventoryService.CSV_HEADERS)
            rows = list(reader)

        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["SKU"], "CSV-1")
        self.assertEqual(row["Name"], "Power Bank")
        self.assertEqual(row["Category"], "Power")
        self.assertEqual(row["Unit Price"], "35.50")
        self.assertEqual(row["Current Stock"], "5")
        self.assertEqual(row["Reorder Level"], "5")
        self.assertEqual(row["Stock Value"], "177.50")
        self.assertEqual(row["Status"], "LOW STOCK")
        self.assertEqual(row["Active"], "Yes")

    # ---- Validation Rules ----

    def test_validation_rejects_invalid_inputs(self) -> None:
        """Blank names/SKUs/references and non-positive prices/quantities raise ValidationError."""
        with self.assertRaises(ValidationError):
            self.service.add_product("   ", "Valid Name", "Audio", 10.0, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("BAD SKU", "Valid Name", "Audio", 10.0, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-A", "   ", "Audio", 10.0, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-B", "Speaker", "Audio", 0, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-C", "Speaker", "Audio", -15.5, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-D", "Speaker", "Audio", True, 2)  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-E", "Speaker", "Audio", 20.0, -1)

        self.service.add_product("SKU-OK", "Speaker", "Audio", 20.0, 2)
        self.service.add_product("SKU-OTHER", "Subwoofer", "Audio", 90.0, 2)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-BAD-INIT", "Mic", "Audio", 15.0, 1, initial_stock=-1)
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-BAD-INIT2", "Mic", "Audio", 15.0, 1, initial_stock="-2")  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            self.service.add_product("SKU-BAD-INIT3", "Mic", "Audio", 15.0, 1, initial_stock=True)  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            self.service.update_product("SKU-OK", name="   ")
        with self.assertRaises(ValidationError):
            self.service.update_product("SKU-OK", unit_price=0)
        with self.assertRaises(ValidationError):
            self.service.update_product("SKU-OK", unit_price=float("nan"))
        with self.assertRaises(DuplicateSKUError):
            self.service.update_product("SKU-OK", new_sku="sku-other")

        case_renamed = self.service.update_product("SKU-OK", new_sku="sku-ok")
        self.assertEqual(case_renamed.sku, "sku-ok")

        with self.assertRaises(ValidationError):
            self.service.receive_stock("SKU-OK", 0, "PO-1")
        with self.assertRaises(ValidationError):
            self.service.receive_stock("SKU-OK", -4, "PO-1")
        with self.assertRaises(ValidationError):
            self.service.receive_stock("SKU-OK", 2.5, "PO-1")  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            self.service.receive_stock("SKU-OK", True, "PO-1")  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            self.service.receive_stock("SKU-OK", 5, "   ")

    # ---- Product Lifecycle & Search ----

    def test_edit_search_and_deactivate_product(self) -> None:
        """Products can be edited, searched across fields, deactivated, and reactivated."""
        self.service.add_product("PER-10", "Gaming Mouse", "Peripherals", 45.0, 4, initial_stock=6)
        updated = self.service.update_product(
            "PER-10",
            name="Pro Gaming Mouse",
            unit_price=49.99,
            reorder_level=3,
        )
        self.assertEqual(updated.name, "Pro Gaming Mouse")
        self.assertEqual(updated.unit_price, 49.99)
        self.assertEqual(updated.current_stock, 6)

        self.assertEqual(len(self.service.search_products("Pro Gaming")), 1)
        self.assertEqual(len(self.service.search_products("Peripherals")), 1)
        self.assertEqual(len(self.service.search_products("PER-10")), 1)

        deactivated = self.service.deactivate_product("PER-10")
        self.assertFalse(deactivated.is_active)
        self.assertEqual(self.service.list_products(include_inactive=False), [])
        self.assertEqual(len(self.service.list_products(include_inactive=True)), 1)

        with self.assertRaises(InactiveProductError):
            self.service.receive_stock("PER-10", 2, "PO-BLOCKED")
        with self.assertRaises(InactiveProductError):
            self.service.issue_stock("PER-10", 1, "INV-BLOCKED")

        reactivated = self.service.reactivate_product("PER-10")
        self.assertTrue(reactivated.is_active)
        self.service.issue_stock("PER-10", 2, "INV-OK")
        self.assertEqual(self.service.get_stock_balance("PER-10"), 4)

    def test_unknown_product_raises_not_found(self) -> None:
        with self.assertRaises(ProductNotFoundError):
            self.service.get_product("DOES-NOT-EXIST")

    # ---- Persistence & Ledger Immutability ----

    def test_sqlite_persistence_across_reopen(self) -> None:
        """Closing and reopening the application retains products, edits, adjustments, and movements."""
        self.service.add_product("PERS-1", "Wi-Fi Router", "Networking", 110.0, 2)
        self.service.update_product("PERS-1", name="Wi-Fi 6 Router", unit_price=125.50, reorder_level=3)
        mv_in = self.service.receive_stock("PERS-1", 12, "PO-PERS")
        self.service.issue_stock("PERS-1", 5, "INV-PERS")
        adj = self.service.adjust_stock(
            "PERS-1",
            quantity_delta=-1,
            reason="Damaged antenna unit",
            related_movement_id=mv_in.id,
            actor="staff",
        )
        self.service.close()

        reopened = InventoryService(db_path=self.db_path)
        try:
            product = reopened.get_product("PERS-1")
            self.assertEqual(product.name, "Wi-Fi 6 Router")
            self.assertEqual(product.unit_price, 125.50)
            self.assertEqual(product.reorder_level, 3)
            self.assertEqual(product.current_stock, 6)
            movements = reopened.list_movements(sku="PERS-1")
            self.assertEqual(len(movements), 3)
            adjustments = reopened.list_movements(sku="PERS-1", adjustments_only=True)
            self.assertEqual(len(adjustments), 1)
            self.assertEqual(adjustments[0].id, adj.id)
            self.assertEqual(adjustments[0].related_movement_id, mv_in.id)
            self.assertEqual(adjustments[0].performed_by, "staff")
        finally:
            reopened.close()

    def test_traceable_stock_adjustments_and_validation(self) -> None:
        """Stock adjustments create traceable append-only ledger records and enforce constraints."""
        self.service.add_product("ADJ-1", "USB-C Cable", "Cables", 12.0, 5)
        self.service.add_product("ADJ-2", "HDMI Cable", "Cables", 15.0, 5)
        orig = self.service.receive_stock("ADJ-1", 10, "PO-ADJ-1")
        other = self.service.receive_stock("ADJ-2", 4, "PO-ADJ-2")

        # Counted physical stock reconciliation down by 2 (10 -> 8) referencing original receipt
        adj_down = self.service.adjust_stock(
            "ADJ-1",
            counted_quantity=8,
            reason="Cycle count correction: short-shipped 2 units",
            related_movement_id=orig.id,
            actor="staff",
        )
        self.assertEqual(adj_down.movement_type, MovementType.OUT)
        self.assertEqual(adj_down.quantity, 2)
        self.assertTrue(adj_down.is_adjustment)
        self.assertEqual(adj_down.related_movement_id, orig.id)
        self.assertEqual(self.service.get_stock_balance("ADJ-1"), 8)

        # Positive delta adjustment (8 -> 11)
        adj_up = self.service.adjust_stock(
            "ADJ-1",
            quantity_delta=3,
            reason="Shelf audit found 3 extra units",
            actor="admin",
        )
        self.assertEqual(adj_up.movement_type, MovementType.IN)
        self.assertEqual(adj_up.quantity, 3)
        self.assertTrue(adj_up.is_adjustment)
        self.assertEqual(self.service.get_stock_balance("ADJ-1"), 11)

        # Original receipt remains untouched in historical ledger
        all_movements = self.service.list_movements(sku="ADJ-1")
        self.assertEqual(len(all_movements), 3)
        orig_after = [m for m in all_movements if m.id == orig.id][0]
        self.assertEqual(orig_after.quantity, 10)
        self.assertFalse(orig_after.is_adjustment)

        # Validation & oversell guards on adjustments
        with self.assertRaises(ValidationError):
            self.service.adjust_stock("ADJ-1", quantity_delta=0, reason="Zero delta")
        with self.assertRaises(ValidationError):
            self.service.adjust_stock("ADJ-1", counted_quantity=11, reason="No change")
        with self.assertRaises(ValidationError):
            self.service.adjust_stock("ADJ-1", quantity_delta=1, reason="   ")
        with self.assertRaises(ValidationError):
            self.service.adjust_stock(
                "ADJ-1", quantity_delta=1, reason="Bad ref", related_movement_id=99999
            )
        with self.assertRaises(ValidationError):
            self.service.adjust_stock(
                "ADJ-1", quantity_delta=1, reason="Cross product ref", related_movement_id=other.id
            )
        with self.assertRaises(InsufficientStockError):
            self.service.adjust_stock("ADJ-1", quantity_delta=-12, reason="Would make stock negative")

    def test_legacy_sqlite_migration_retains_existing_records(self) -> None:
        """Opening a pre-upgrade SQLite DB migrates traceability columns without data loss."""
        legacy_db = Path(self.temp_dir.name) / "legacy.db"
        conn = sqlite3.connect(legacy_db)
        try:
            conn.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sku TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    unit_price REAL NOT NULL,
                    reorder_level INTEGER NOT NULL DEFAULT 0,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER NOT NULL,
                    movement_type TEXT NOT NULL CHECK (movement_type IN ('IN', 'OUT')),
                    quantity INTEGER NOT NULL CHECK (quantity > 0),
                    movement_at TEXT NOT NULL,
                    reference TEXT NOT NULL,
                    performed_by TEXT NOT NULL DEFAULT 'system',
                    created_at TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
                );
                INSERT INTO products (sku, name, category, unit_price, reorder_level)
                VALUES ('LEG-1', 'Legacy Cable', 'Cables', 9.99, 3);
                INSERT INTO stock_movements (product_id, movement_type, quantity, movement_at, reference, performed_by)
                VALUES (1, 'IN', 7, '2026-12-01T10:00:00', 'PO-LEGACY', 'admin');
                """
            )
            conn.commit()
        finally:
            conn.close()

        migrated = InventoryService(db_path=legacy_db)
        try:
            product = migrated.get_product("LEG-1")
            self.assertEqual(product.current_stock, 7)
            movements = migrated.list_movements(sku="LEG-1")
            self.assertEqual(len(movements), 1)
            self.assertFalse(movements[0].is_adjustment)
            self.assertIsNone(movements[0].related_movement_id)

            migrated.adjust_stock("LEG-1", quantity_delta=-2, reason="Stocktake check")
            self.assertEqual(migrated.get_stock_balance("LEG-1"), 5)
        finally:
            migrated.close()

    def test_cli_subcommands_persistence(self) -> None:
        """CLI subcommands support product lifecycle, movements, adjustments, and persistence."""
        cli_db = Path(self.temp_dir.name) / "cli_test.db"
        csv_out = Path(self.temp_dir.name) / "cli_report.csv"

        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(
                run_cli(
                    [
                        "--db", str(cli_db), "add",
                        "--sku", "CLI-1", "--name", "USB Hub", "--category", "Accessories",
                        "--price", "29.99", "--reorder", "4", "--initial", "10",
                    ]
                ),
                0,
            )
            self.assertEqual(
                run_cli(["--db", str(cli_db), "--user", "staff", "issue", "CLI-1", "3", "--ref", "INV-CLI"]),
                0,
            )
            self.assertEqual(
                run_cli(
                    [
                        "--db", str(cli_db), "--user", "staff", "adjust",
                        "CLI-1", "--delta", "-2", "--reason", "Damaged stock write-off",
                    ]
                ),
                0,
            )
            self.assertEqual(
                run_cli(["--db", str(cli_db), "movements", "--sku", "CLI-1", "--adjustments-only"]),
                0,
            )
            self.assertEqual(
                run_cli(["--db", str(cli_db), "export", "--out", str(csv_out)]),
                0,
            )
            # Invalid negative issue via CLI fails cleanly with non-zero exit code
            self.assertEqual(
                run_cli(["--db", str(cli_db), "issue", "CLI-1", "99", "--ref", "INV-OVERSELL"]),
                1,
            )

        output = buf.getvalue()
        self.assertIn("Added 'CLI-1'", output)
        self.assertIn("[ADJ] Damaged stock write-off", output)
        self.assertIn("Cannot issue 99 unit(s)", output)

        self.assertTrue(csv_out.exists())
        with csv_out.open("r", newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["SKU"], "CLI-1")
        self.assertEqual(rows[0]["Current Stock"], "5")

    def test_historical_movements_cannot_be_overwritten_or_deleted(self) -> None:
        """Database triggers block silent updates or deletions of stock_movements."""
        self.service.add_product("IMM-1", "Ethernet Switch", "Networking", 65.0, 2)
        mv = self.service.receive_stock("IMM-1", 9, "PO-IMM")

        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            with self.assertRaises(sqlite3.DatabaseError):
                conn.execute(
                    "UPDATE stock_movements SET quantity = 999 WHERE id = ?", (mv.id,)
                )
            with self.assertRaises(sqlite3.DatabaseError):
                conn.execute("DELETE FROM stock_movements WHERE id = ?", (mv.id,))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM products WHERE sku = 'IMM-1'")
        finally:
            conn.close()

    # ---- Concurrency / Transaction Safety ----

    def test_concurrent_issue_prevents_overselling(self) -> None:
        """Concurrent threads issuing stock cannot drive balance negative."""
        self.service.add_product("RACE-1", "NVMe SSD 2TB", "Storage", 159.0, 2)
        self.service.receive_stock("RACE-1", 5, "PO-RACE")

        def attempt_issue(idx: int) -> bool:
            worker = InventoryService(db_path=self.db_path, auto_init=False)
            try:
                worker.issue_stock("RACE-1", 2, f"CONC-{idx}")
                return True
            except InsufficientStockError:
                return False
            finally:
                worker.close()

        with ThreadPoolExecutor(max_workers=5) as pool:
            outcomes = list(pool.map(attempt_issue, range(5)))

        successes = sum(1 for ok in outcomes if ok)
        self.assertEqual(successes, 2)
        self.assertEqual(self.service.get_stock_balance("RACE-1"), 1)

    # ---- Daily Summary & Stretch Goals ----

    def test_daily_movement_summary(self) -> None:
        """Daily summary aggregates IN/OUT quantities accurately for the selected date."""
        self.service.add_product("DAY-1", "Webcam HD", "Peripherals", 55.0, 3)
        self.service.receive_stock(
            "DAY-1", 10, "PO-YESTERDAY", movement_at="2026-12-04T09:00:00"
        )
        self.service.receive_stock(
            "DAY-1", 4, "PO-TODAY", movement_at="2026-12-05T10:15:00"
        )
        self.service.issue_stock(
            "DAY-1", 3, "INV-TODAY-1", movement_at="2026-12-05T11:30:00"
        )
        self.service.issue_stock(
            "DAY-1", 2, "INV-TODAY-2", movement_at="2026-12-05T14:00:00"
        )

        summary = self.service.get_daily_movement_summary("2026-12-05")
        self.assertEqual(summary.summary_date, "2026-12-05")
        self.assertEqual(summary.total_received, 4)
        self.assertEqual(summary.total_issued, 5)
        self.assertEqual(summary.net_change, -1)
        self.assertEqual(summary.transaction_count, 3)
        self.assertEqual(len(summary.items), 1)
        self.assertEqual(summary.items[0].sku, "DAY-1")

    def test_user_roles_rbac_admin_vs_staff(self) -> None:
        """Staff can handle stock movements and reports, while Admin owns catalog mutations."""
        self.service.add_product("RBAC-1", "USB Microphone", "Audio", 69.0, 4, actor="admin")

        # Staff cannot add, edit, deactivate products, or create users
        with self.assertRaises(PermissionDeniedError):
            self.service.add_product("RBAC-2", "Unauthorized", "Audio", 10.0, 1, actor="staff")
        with self.assertRaises(PermissionDeniedError):
            self.service.update_product("RBAC-1", unit_price=50.0, actor="staff")
        with self.assertRaises(PermissionDeniedError):
            self.service.deactivate_product("RBAC-1", actor="staff")
        with self.assertRaises(PermissionDeniedError):
            self.service.create_user("cashier2", "Second Cashier", UserRole.STAFF, actor="staff")

        # Staff CAN receive & issue stock and view reports
        mv_in = self.service.receive_stock("RBAC-1", 6, "PO-STAFF", actor="staff")
        mv_out = self.service.issue_stock("RBAC-1", 2, "INV-STAFF", actor="staff")
        self.assertEqual(mv_in.performed_by, "staff")
        self.assertEqual(mv_out.performed_by, "staff")
        self.assertEqual(self.service.get_stock_balance("RBAC-1"), 4)

    def test_reorder_suggestions_from_weekly_sales(self) -> None:
        """Reorder suggestion computes weekly sales velocity and suggested order quantity."""
        ref_now = datetime(2026, 12, 5, 12, 0, 0)
        self.service.add_product("VEL-1", "Fast Charger", "Power", 25.0, reorder_level=5)
        self.service.receive_stock(
            "VEL-1", 30, "PO-INIT", movement_at=(ref_now - timedelta(days=20)).isoformat()
        )
        # Sell 24 units over 28 days (= 6.0 units/week), remaining = 6.
        # Safety reorder_level = 5; 2 weeks demand = ceil(6.0 * 2) = 12.
        # Target = 5 + 12 = 17 -> suggested_order_qty = 17 - 6 = 11.
        self.service.issue_stock(
            "VEL-1", 16, "POS-W1", movement_at=(ref_now - timedelta(days=14)).isoformat()
        )
        self.service.issue_stock(
            "VEL-1", 8, "POS-W2", movement_at=(ref_now - timedelta(days=2)).isoformat()
        )
        # Stocktake write-off adjustment should reduce stock to 4 without inflating sales velocity
        self.service.adjust_stock(
            "VEL-1",
            quantity_delta=-2,
            reason="Damaged packaging write-off",
            movement_at=(ref_now - timedelta(days=1)).isoformat(),
        )

        suggestions = self.service.get_reorder_suggestions(
            lookback_days=28, target_weeks_cover=2.0, as_of=ref_now
        )
        self.assertEqual(len(suggestions), 1)
        sug = suggestions[0]
        self.assertEqual(sug.sku, "VEL-1")
        self.assertEqual(sug.current_stock, 4)
        self.assertEqual(sug.total_sold_in_window, 24)
        self.assertEqual(sug.avg_weekly_sales, 6.0)
        self.assertEqual(sug.target_stock_level, 17)
        self.assertEqual(sug.suggested_order_qty, 13)
        self.assertEqual(sug.estimated_order_cost, 325.0)


if __name__ == "__main__":
    unittest.main()
