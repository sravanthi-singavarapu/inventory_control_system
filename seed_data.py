"""Populate sample electronics retail inventory data and export an initial CSV report."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.service import InventoryService

DEFAULT_REPORT_PATH = Path(__file__).resolve().parent / "reports" / "stock_report.csv"


def seed_sample_data(
    db_path: str | Path = DEFAULT_DB_PATH,
    csv_path: str | Path = DEFAULT_REPORT_PATH,
    reset: bool = False,
) -> Path:
    """Create sample electronics products, historical stock movements, and a CSV report."""
    db_file = Path(db_path)
    if reset and db_file.exists():
        db_file.unlink()

    service = InventoryService(db_path=db_file, default_actor="admin")
    try:
        if service.list_products(include_inactive=True):
            print(f"Database already contains products at {db_file}. Use --reset to rebuild.")
            exported = service.export_stock_report_csv(csv_path)
            return exported

        now = datetime.now().replace(minute=0, second=0, microsecond=0)

        sample_products = [
            ("ELEC-1001", "USB-C Fast Charger 65W", "Cables & Power", 29.99, 10),
            ("ELEC-1002", "Wireless Mechanical Keyboard", "Peripherals", 79.50, 5),
            ("ELEC-1003", "Noise-Cancelling Headphones", "Audio", 149.00, 4),
            ("ELEC-1004", "1TB NVMe Portable SSD", "Storage", 94.99, 6),
            ("ELEC-1005", "HDMI 2.1 Braided Cable 2m", "Cables & Power", 14.99, 12),
            ("ELEC-1006", "27-inch 4K IPS Monitor", "Displays", 329.00, 3),
            ("ELEC-1007", "Wi-Fi 6 Dual-Band Router", "Networking", 119.00, 5),
            ("ELEC-1008", "Ergonomic Wireless Mouse", "Peripherals", 34.50, 8),
            ("ELEC-1009", "Bluetooth Portable Speaker", "Audio", 49.99, 5),
            ("ELEC-1010", "Micro-USB Legacy Cable 1m", "Cables & Power", 6.99, 5),
        ]

        for sku, name, category, price, reorder in sample_products:
            service.add_product(
                sku=sku,
                name=name,
                category=category,
                unit_price=price,
                reorder_level=reorder,
                actor="admin",
            )

        # Record realistic supplier deliveries (IN) and retail sales (OUT)
        movements = [
            # ELEC-1001: 40 received, 32 sold -> 8 remaining (LOW STOCK, reorder=10)
            ("ELEC-1001", "IN", 40, -14, "PO-8801 Supplier Batch", "admin"),
            ("ELEC-1001", "OUT", 12, -10, "POS-Batch Week 1", "staff"),
            ("ELEC-1001", "OUT", 14, -4, "POS-Batch Week 2", "staff"),
            ("ELEC-1001", "OUT", 6, 0, "INV-3011 Walk-in Sales", "staff"),
            # ELEC-1002: 15 received, 5 sold -> 10 remaining (OK, reorder=5)
            ("ELEC-1002", "IN", 15, -12, "PO-8802 Peripheral Stock", "admin"),
            ("ELEC-1002", "OUT", 3, -6, "INV-2990 Office Bundle", "staff"),
            ("ELEC-1002", "OUT", 2, 0, "INV-3012 Counter Sale", "staff"),
            # ELEC-1003: 10 received, 6 sold -> 4 remaining (AT THRESHOLD: 4 <= 4 LOW STOCK)
            ("ELEC-1003", "IN", 10, -10, "PO-8805 Audio Shipment", "admin"),
            ("ELEC-1003", "OUT", 4, -5, "INV-2995 Retail Sales", "staff"),
            ("ELEC-1003", "OUT", 2, 0, "INV-3014 Counter Sale", "staff"),
            # ELEC-1004: 20 received, 9 sold -> 11 remaining (OK, reorder=6)
            ("ELEC-1004", "IN", 20, -11, "PO-8807 Storage Restock", "admin"),
            ("ELEC-1004", "OUT", 6, -7, "INV-2984 Tech Upgrade", "staff"),
            ("ELEC-1004", "OUT", 3, -1, "INV-3004 Online Order", "staff"),
            # ELEC-1005: 50 received, 25 sold -> 25 remaining (OK, reorder=12)
            ("ELEC-1005", "IN", 50, -15, "PO-8809 Cable Bulk Order", "admin"),
            ("ELEC-1005", "OUT", 20, -8, "POS-Weekly Sales", "staff"),
            ("ELEC-1005", "OUT", 5, 0, "INV-3015 Bundle Add-on", "staff"),
            # ELEC-1006: 6 received, 4 sold -> 2 remaining (LOW STOCK, reorder=3)
            ("ELEC-1006", "IN", 6, -9, "PO-8812 Display Delivery", "admin"),
            ("ELEC-1006", "OUT", 4, -3, "INV-3001 Studio Setup", "staff"),
            # ELEC-1007: 12 received, 2 sold -> 10 remaining (OK, reorder=5)
            ("ELEC-1007", "IN", 12, -10, "PO-8814 Network Stock", "admin"),
            ("ELEC-1007", "OUT", 2, -2, "INV-3002 Home Office", "staff"),
            # ELEC-1008: 10 received, 10 sold -> 0 remaining (OUT OF STOCK, reorder=8)
            ("ELEC-1008", "IN", 10, -14, "PO-8815 Mouse Delivery", "admin"),
            ("ELEC-1008", "OUT", 7, -7, "INV-2988 Bulk Order", "staff"),
            ("ELEC-1008", "OUT", 3, -1, "INV-3009 Counter Sale", "staff"),
            # ELEC-1009: 14 received, 4 sold -> 10 remaining (OK, reorder=5)
            ("ELEC-1009", "IN", 14, -8, "PO-8818 Audio Restock", "admin"),
            ("ELEC-1009", "OUT", 4, 0, "INV-3016 Weekend Promo", "staff"),
            # ELEC-1010: legacy item with 3 units left, then deactivated
            ("ELEC-1010", "IN", 3, -20, "PO-8700 Legacy Stock", "admin"),
        ]

        for sku, mtype, qty, day_offset, ref, actor in movements:
            ts = (now + timedelta(days=day_offset)).isoformat()
            if mtype == "IN":
                service.receive_stock(sku, qty, ref, movement_at=ts, actor=actor)
            else:
                service.issue_stock(sku, qty, ref, movement_at=ts, actor=actor)

        # Deactivate legacy discontinued product
        service.deactivate_product("ELEC-1010", actor="admin")

        exported = service.export_stock_report_csv(csv_path, include_inactive=False)
        print(f"Seeded 10 sample products (9 active, 1 deactivated) in {db_file}")
        print(f"Exported initial stock report CSV to {exported}")
        return exported
    finally:
        service.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed sample electronics retail data.")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite DB path")
    parser.add_argument("--csv", default=str(DEFAULT_REPORT_PATH), help="Sample CSV output path")
    parser.add_argument(
        "--reset", action="store_true", help="Delete and rebuild database before seeding"
    )
    args = parser.parse_args()
    seed_sample_data(db_path=args.db, csv_path=args.csv, reset=args.reset)


if __name__ == "__main__":
    main()
