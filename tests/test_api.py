"""Tests for the optional FastAPI REST endpoints in api.py."""

from __future__ import annotations

import csv
import io
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from api import create_app


class InventoryApiTestCase(unittest.TestCase):
    """End-to-end HTTP endpoint tests via FastAPI TestClient."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "api_test.db"
        self.app = create_app(db_path=self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self.app.state.service.close()
        self.temp_dir.cleanup()

    def test_product_lookup_stock_updates_and_reports(self) -> None:
        # Admin creates product
        res = self.client.post(
            "/products",
            headers={"X-Actor": "admin"},
            json={
                "sku": "API-101",
                "name": "USB-C Dock",
                "category": "Accessories",
                "unit_price": 59.99,
                "reorder_level": 4,
                "initial_stock": 0,
            },
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["current_stock"], 0)

        # Duplicate SKU rejected with 409
        dup = self.client.post(
            "/products",
            headers={"X-Actor": "admin"},
            json={
                "sku": "API-101",
                "name": "Duplicate Dock",
                "category": "Accessories",
                "unit_price": 59.99,
                "reorder_level": 4,
            },
        )
        self.assertEqual(dup.status_code, 409)

        # Staff cannot create products (403)
        forbidden = self.client.post(
            "/products",
            headers={"X-Actor": "staff"},
            json={
                "sku": "API-102",
                "name": "Blocked Item",
                "category": "Accessories",
                "unit_price": 19.99,
                "reorder_level": 2,
            },
        )
        self.assertEqual(forbidden.status_code, 403)

        # Staff receives 10 units and issues 6 units -> 4 remaining (at reorder level)
        r_in = self.client.post(
            "/stock/receive",
            headers={"X-Actor": "staff"},
            json={"sku": "API-101", "quantity": 10, "reference": "PO-API-1"},
        )
        self.assertEqual(r_in.status_code, 201)
        self.assertEqual(r_in.json()["current_stock"], 10)

        r_out = self.client.post(
            "/stock/issue",
            headers={"X-Actor": "staff"},
            json={"sku": "API-101", "quantity": 6, "reference": "INV-API-1"},
        )
        self.assertEqual(r_out.status_code, 201)
        self.assertEqual(r_out.json()["current_stock"], 4)
        self.assertTrue(r_out.json()["is_low_stock"])

        # Oversell blocked with 400
        oversell = self.client.post(
            "/stock/issue",
            headers={"X-Actor": "staff"},
            json={"sku": "API-101", "quantity": 5, "reference": "INV-API-FAIL"},
        )
        self.assertEqual(oversell.status_code, 400)

        # Lookup and low-stock endpoints
        lookup = self.client.get("/products/API-101")
        self.assertEqual(lookup.status_code, 200)
        self.assertEqual(lookup.json()["current_stock"], 4)

        low = self.client.get("/reports/low-stock")
        self.assertEqual(low.status_code, 200)
        self.assertEqual([item["sku"] for item in low.json()], ["API-101"])

        # CSV export endpoint
        csv_res = self.client.get("/reports/stock-csv")
        self.assertEqual(csv_res.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(csv_res.text)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["SKU"], "API-101")
        self.assertEqual(rows[0]["Current Stock"], "4")

    def test_business_rules_adjustments_validation_and_persistence(self) -> None:
        # Boolean numeric values rejected cleanly
        bad_bool = self.client.post(
            "/products",
            headers={"X-Actor": "admin"},
            json={
                "sku": "API-BOOL",
                "name": "Bad Price",
                "category": "Audio",
                "unit_price": True,
                "reorder_level": 2,
            },
        )
        self.assertEqual(bad_bool.status_code, 422)

        # Create two products to test edit, search, adjustment, and deactivation
        self.assertEqual(
            self.client.post(
                "/products",
                headers={"X-Actor": "admin"},
                json={
                    "sku": "API-201",
                    "name": "Wireless Headset",
                    "category": "Audio",
                    "unit_price": 89.50,
                    "reorder_level": 3,
                    "initial_stock": 10,
                },
            ).status_code,
            201,
        )
        self.assertEqual(
            self.client.post(
                "/products",
                headers={"X-Actor": "admin"},
                json={
                    "sku": "API-202",
                    "name": "USB Microphone",
                    "category": "Audio",
                    "unit_price": 49.00,
                    "reorder_level": 2,
                },
            ).status_code,
            201,
        )

        # Blank name and duplicate SKU rejected on PATCH
        self.assertEqual(
            self.client.patch(
                "/products/API-201",
                headers={"X-Actor": "admin"},
                json={"name": "   "},
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                "/products/API-201",
                headers={"X-Actor": "admin"},
                json={"new_sku": "api-202"},
            ).status_code,
            409,
        )

        # Search by category
        search_res = self.client.get("/products", params={"q": "Audio"})
        self.assertEqual(search_res.status_code, 200)
        self.assertEqual(len(search_res.json()), 2)

        # Traceable stock adjustment via counted_quantity (10 -> 7)
        adj_res = self.client.post(
            "/stock/adjust",
            headers={"X-Actor": "staff"},
            json={
                "sku": "API-201",
                "counted_quantity": 7,
                "reason": "Physical stocktake reconciliation",
                "movement_at": "2026-12-05T10:30:00",
            },
        )
        self.assertEqual(adj_res.status_code, 201)
        self.assertEqual(adj_res.json()["current_stock"], 7)
        self.assertTrue(adj_res.json()["movement"]["is_adjustment"])

        # Boolean quantity rejected on stock movement
        bad_qty = self.client.post(
            "/stock/receive",
            headers={"X-Actor": "staff"},
            json={"sku": "API-201", "quantity": True, "reference": "PO-BOOL"},
        )
        self.assertEqual(bad_qty.status_code, 422)

        # Adjustments filter and daily summary
        adj_list = self.client.get("/movements", params={"sku": "API-201", "adjustments_only": True})
        self.assertEqual(adj_list.status_code, 200)
        self.assertEqual(len(adj_list.json()), 1)

        daily = self.client.get("/reports/daily-summary", params={"date": "2026-12-05"})
        self.assertEqual(daily.status_code, 200)
        self.assertEqual(daily.json()["total_issued"], 3)

        reord = self.client.get(
            "/reports/reorder-suggestions",
            params={"lookback_days": 28, "target_weeks_cover": 2.0},
        )
        self.assertEqual(reord.status_code, 200)
        self.assertEqual(len(reord.json()), 2)

        # Deactivate blocks stock movements, reactivate restores
        self.assertEqual(
            self.client.post("/products/API-201/deactivate", headers={"X-Actor": "admin"}).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/stock/adjust",
                headers={"X-Actor": "staff"},
                json={"sku": "API-201", "quantity_delta": 1, "reason": "Blocked while inactive"},
            ).status_code,
            400,
        )

        # Persistence across reopening FastAPI app with same SQLite DB
        self.client.close()
        self.app.state.service.close()
        reopened_app = create_app(db_path=self.db_path)
        reopened_client = TestClient(reopened_app)
        try:
            persisted = reopened_client.get("/products/API-201")
            self.assertEqual(persisted.status_code, 200)
            self.assertEqual(persisted.json()["current_stock"], 7)
            self.assertFalse(persisted.json()["is_active"])
        finally:
            reopened_client.close()
            reopened_app.state.service.close()

    def test_web_ui_static_assets_health_users_and_autoseed(self) -> None:
        home_res = self.client.get("/")
        self.assertEqual(home_res.status_code, 200)
        self.assertIn("Inventory &amp; Stock Control System", home_res.text)

        css_res = self.client.get("/static/styles.css")
        self.assertEqual(css_res.status_code, 200)
        js_res = self.client.get("/static/app.js")
        self.assertEqual(js_res.status_code, 200)

        health_res = self.client.get("/health")
        self.assertEqual(health_res.status_code, 200)
        self.assertEqual(health_res.json()["status"], "ok")

        # List and create users (RBAC enforced)
        users_res = self.client.get("/users")
        self.assertEqual(users_res.status_code, 200)
        self.assertEqual({u["username"] for u in users_res.json()}, {"admin", "staff"})

        self.assertEqual(
            self.client.post(
                "/users",
                headers={"X-Actor": "staff"},
                json={"username": "blocked", "full_name": "Blocked User", "role": "STAFF"},
            ).status_code,
            403,
        )
        created_user = self.client.post(
            "/users",
            headers={"X-Actor": "admin"},
            json={"username": "manager1", "full_name": "Store Manager", "role": "ADMIN"},
        )
        self.assertEqual(created_user.status_code, 201)
        self.assertEqual(created_user.json()["role"], "ADMIN")

        dup_user = self.client.post(
            "/users",
            headers={"X-Actor": "admin"},
            json={"username": "manager1", "full_name": "Duplicate", "role": "STAFF"},
        )
        self.assertEqual(dup_user.status_code, 400)

        # Auto-seed populates 10 sample products on an empty database when enabled
        seeded_db = Path(self.temp_dir.name) / "autoseed.db"
        seeded_app = create_app(db_path=seeded_db, auto_seed=True)
        seeded_client = TestClient(seeded_app)
        try:
            all_products = seeded_client.get("/products", params={"include_inactive": True})
            self.assertEqual(all_products.status_code, 200)
            self.assertEqual(len(all_products.json()), 10)
            seeded_health = seeded_client.get("/health")
            self.assertEqual(seeded_health.json()["active_products"], 9)
        finally:
            seeded_client.close()
            seeded_app.state.service.close()


if __name__ == "__main__":
    unittest.main()
