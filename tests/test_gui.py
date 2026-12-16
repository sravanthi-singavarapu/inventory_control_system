"""Tests for the Tkinter desktop GUI application."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import tempfile
import tkinter as tk
import unittest

from inventory_system.gui import FormField, InventoryDesktopApp, _FormDialog


class InventoryDesktopGuiTestCase(unittest.TestCase):
    """Verify desktop GUI initialization, data binding, dialogs, and persistence."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "gui_test.db"
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = InventoryDesktopApp(self.root, db_path=self.db_path, default_actor="admin")

    def tearDown(self) -> None:
        try:
            if self.root.winfo_exists():
                self.app.on_close()
        except tk.TclError:
            self.app.service.close()
        self.temp_dir.cleanup()

    def test_gui_populates_catalogue_movements_reports_and_persists(self) -> None:
        today = date.today().isoformat()
        self.app.service.add_product(
            "GUI-101", "Smart Monitor", "Displays", 299.00, reorder_level=4, initial_stock=6
        )
        self.app.service.issue_stock(
            "GUI-101", 3, "INV-GUI-1", movement_at=f"{today}T10:00:00", actor="staff"
        )
        self.app.service.adjust_stock(
            "GUI-101",
            quantity_delta=-1,
            reason="Display stand demo unit",
            movement_at=f"{today}T11:00:00",
            actor="admin",
        )
        self.app.refresh_all()

        self.assertEqual(self.app._kpi_products_var.get(), "1")
        self.assertEqual(self.app._kpi_units_var.get(), "2")
        self.assertEqual(self.app._kpi_low_var.get(), "1")

        self.assertEqual(len(self.app.catalogue_tree.get_children()), 1)
        self.assertEqual(len(self.app.movements_tree.get_children()), 3)
        self.assertEqual(len(self.app.low_stock_tree.get_children()), 1)
        self.assertEqual(len(self.app.daily_items_tree.get_children()), 1)
        self.assertEqual(len(self.app.reorder_tree.get_children()), 1)

        # Search filtering inside GUI
        self.app._search_var.set("NoMatchKeyword")
        self.app.refresh_catalogue()
        self.assertEqual(len(self.app.catalogue_tree.get_children()), 0)

        self.app._clear_search()
        self.assertEqual(len(self.app.catalogue_tree.get_children()), 1)

        # Close and reopen GUI against same SQLite DB to verify persistence
        self.app.on_close()
        reopened_root = tk.Tk()
        reopened_root.withdraw()
        reopened_app = InventoryDesktopApp(
            reopened_root, db_path=self.db_path, default_actor="admin"
        )
        try:
            self.assertEqual(reopened_app._kpi_products_var.get(), "1")
            self.assertEqual(reopened_app._kpi_units_var.get(), "2")
            self.assertEqual(len(reopened_app.movements_tree.get_children()), 3)
        finally:
            reopened_app.on_close()

    def test_form_dialog_surfaces_validation_errors_without_closing(self) -> None:
        fields = [
            FormField("sku", "SKU", default="   "),
            FormField("name", "Name", default="Widget"),
            FormField("category", "Category", default="Audio"),
            FormField("price", "Price", default="10.00"),
        ]

        def submit(vals: dict[str, str]) -> None:
            self.app.service.add_product(
                vals["sku"], vals["name"], vals["category"], vals["price"]  # type: ignore[arg-type]
            )

        dialog = _FormDialog(self.root, "Test Validation", fields, submit)
        dialog._handle_submit()
        self.assertTrue(dialog.winfo_exists())
        self.assertIn("SKU cannot be blank", dialog._error_var.get())
        dialog.destroy()


if __name__ == "__main__":
    unittest.main()
