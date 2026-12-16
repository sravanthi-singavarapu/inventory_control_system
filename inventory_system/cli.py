"""Interactive and command-line interface for the Inventory & Stock Control System."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import Optional, Sequence

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.exceptions import InventoryError
from inventory_system.models import Product, ReorderSuggestion, StockMovement
from inventory_system.service import InventoryService


def _truncate(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    if width <= 3:
        return text[:width]
    return text[: width - 3] + "..."


def print_products_table(products: Sequence[Product], title: str = "Product Catalogue") -> None:
    """Render a clean tabular list of products."""
    print(f"\n=== {title} ({len(products)} item(s)) ===")
    if not products:
        print("  No products found.")
        return

    header = (
        f"{'SKU':<12} {'Name':<28} {'Category':<16} "
        f"{'Price':>9} {'Stock':>7} {'Reorder':>8} {'Status':<13}"
    )
    print(header)
    print("-" * len(header))
    for p in products:
        print(
            f"{_truncate(p.sku, 12):<12} "
            f"{_truncate(p.name, 28):<28} "
            f"{_truncate(p.category, 16):<16} "
            f"{p.unit_price:>9.2f} "
            f"{p.current_stock:>7d} "
            f"{p.reorder_level:>8d} "
            f"{p.stock_status:<13}"
        )


def print_movements_table(
    movements: Sequence[StockMovement], title: str = "Stock Movement History"
) -> None:
    """Render a clean tabular ledger of stock movements."""
    print(f"\n=== {title} ({len(movements)} record(s)) ===")
    if not movements:
        print("  No movements found.")
        return

    header = (
        f"{'ID':>4} {'Date/Time':<19} {'SKU':<12} {'Type':<4} "
        f"{'Qty':>5} {'By':<10} {'Reference / Reason'}"
    )
    print(header)
    print("-" * (len(header) + 12))
    for m in movements:
        adj_tag = ""
        if m.is_adjustment:
            adj_tag = (
                f"[ADJ ref#{m.related_movement_id}] "
                if m.related_movement_id is not None
                else "[ADJ] "
            )
        print(
            f"{m.id:>4} "
            f"{m.movement_at[:19]:<19} "
            f"{_truncate(m.sku, 12):<12} "
            f"{m.movement_type.value:<4} "
            f"{m.quantity:>5d} "
            f"{_truncate(m.performed_by, 10):<10} "
            f"{adj_tag}{m.reference}"
        )


def print_reorder_suggestions(
    suggestions: Sequence[ReorderSuggestion], days: int, weeks: float
) -> None:
    """Render reorder recommendations based on average weekly sales."""
    print(f"\n=== Reorder Suggestions ({days}-day window, {weeks:g} wk target) ===")
    if not suggestions:
        print("  No active products found.")
        return

    header = (
        f"{'SKU':<12} {'Name':<24} {'Stock':>6} {'Reord':>6} "
        f"{'Avg/Wk':>7} {'Target':>7} {'Order':>6} {'Est.Cost':>10}"
    )
    print(header)
    print("-" * len(header))
    for s in suggestions:
        cost = s.estimated_order_cost or 0.0
        print(
            f"{_truncate(s.sku, 12):<12} "
            f"{_truncate(s.product_name, 24):<24} "
            f"{s.current_stock:>6d} "
            f"{s.reorder_level:>6d} "
            f"{s.avg_weekly_sales:>7.2f} "
            f"{s.target_stock_level:>7d} "
            f"{s.suggested_order_qty:>6d} "
            f"{cost:>10.2f}"
        )


def _prompt(label: str, default: Optional[str] = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    raw = input(f"{label}{suffix}: ").strip()
    if not raw and default is not None:
        return default
    return raw


def _interactive_loop(service: InventoryService) -> int:
    """Run the interactive menu-driven console application."""
    print("\n============================================================")
    print("   ELECTRONICS RETAIL - INVENTORY & STOCK CONTROL SYSTEM")
    print("============================================================")

    while True:
        user = service.get_active_user()
        low_count = len(service.get_low_stock_report())
        print(f"\nActive User: {user.username} ({user.role.value}) | Low-Stock Alerts: {low_count}")
        print("------------------------------------------------------------")
        print(" 1. View Products")
        print(" 2. Search Products (SKU / Name / Category)")
        print(" 3. Add Product [Admin]")
        print(" 4. Edit Product [Admin]")
        print(" 5. Deactivate / Reactivate Product [Admin]")
        print(" 6. Receive Stock (IN)")
        print(" 7. Issue Stock / Sale (OUT)")
        print(" 8. Adjust / Reconcile Stock (Traceable)")
        print(" 9. View Movement History")
        print("10. Low-Stock Report")
        print("11. Daily Movement Summary")
        print("12. Export Stock Report to CSV")
        print("13. Reorder Suggestions (Weekly Sales)")
        print("14. Switch User / Manage Users")
        print(" 0. Exit")

        choice = input("\nSelect an option (0-14): ").strip()
        try:
            if choice == "1":
                include_inactive = _prompt("Include deactivated products? (y/n)", "n").lower() == "y"
                print_products_table(service.list_products(include_inactive=include_inactive))

            elif choice == "2":
                query = _prompt("Search keyword (SKU, name, or category)")
                include_inactive = _prompt("Include deactivated products? (y/n)", "n").lower() == "y"
                results = service.search_products(query, include_inactive=include_inactive)
                print_products_table(results, title=f"Search Results for '{query}'")

            elif choice == "3":
                sku = _prompt("SKU (e.g. ELEC-101)")
                name = _prompt("Product name")
                category = _prompt("Category (e.g. Audio, Cables, Storage)")
                price = _prompt("Unit price")
                reorder = _prompt("Reorder level", "5")
                initial = _prompt("Opening stock quantity", "0")
                created = service.add_product(
                    sku=sku,
                    name=name,
                    category=category,
                    unit_price=price,  # type: ignore[arg-type]
                    reorder_level=reorder,  # type: ignore[arg-type]
                    initial_stock=initial,  # type: ignore[arg-type]
                )
                print(f"[OK] Added '{created.sku}' - {created.name} (Stock: {created.current_stock})")

            elif choice == "4":
                sku = _prompt("Existing product SKU to edit")
                current = service.get_product(sku)
                print(f"Editing '{current.sku}' ({current.name}). Press Enter to keep existing value.")
                new_sku = _prompt("New SKU", current.sku)
                name = _prompt("Name", current.name)
                category = _prompt("Category", current.category)
                price = _prompt("Unit price", f"{current.unit_price:.2f}")
                reorder = _prompt("Reorder level", str(current.reorder_level))
                updated = service.update_product(
                    sku=current.sku,
                    new_sku=new_sku,
                    name=name,
                    category=category,
                    unit_price=price,  # type: ignore[arg-type]
                    reorder_level=reorder,  # type: ignore[arg-type]
                )
                print(f"[OK] Updated '{updated.sku}' - {updated.name}")

            elif choice == "5":
                sku = _prompt("Product SKU")
                action = _prompt("Action: (d)eactivate or (r)eactivate", "d").lower()
                if action.startswith("r"):
                    updated = service.reactivate_product(sku)
                    print(f"[OK] Reactivated '{updated.sku}'.")
                else:
                    updated = service.deactivate_product(sku)
                    print(f"[OK] Deactivated '{updated.sku}'.")

            elif choice == "6":
                sku = _prompt("Product SKU")
                qty = _prompt("Quantity received")
                ref = _prompt("Reference / supplier note (e.g. PO-2026-01)")
                when = _prompt("Date/time ISO (leave blank for now)", "") or None
                mv = service.receive_stock(sku, qty, ref, movement_at=when)  # type: ignore[arg-type]
                balance = service.get_stock_balance(sku)
                print(
                    f"[OK] Recorded IN +{mv.quantity} for '{mv.sku}' at {mv.movement_at}. "
                    f"Current stock: {balance}"
                )

            elif choice == "7":
                sku = _prompt("Product SKU")
                qty = _prompt("Quantity issued")
                ref = _prompt("Reference / sale order (e.g. INV-1042)")
                when = _prompt("Date/time ISO (leave blank for now)", "") or None
                mv = service.issue_stock(sku, qty, ref, movement_at=when)  # type: ignore[arg-type]
                product = service.get_product(sku)
                print(
                    f"[OK] Recorded OUT -{mv.quantity} for '{mv.sku}' at {mv.movement_at}. "
                    f"Current stock: {product.current_stock}"
                )
                if product.is_low_stock:
                    print(
                        f"[ALERT] '{product.sku}' is at/below reorder level "
                        f"({product.current_stock} <= {product.reorder_level})!"
                    )

            elif choice == "8":
                sku = _prompt("Product SKU")
                mode = _prompt("Adjust by (d)elta (+/-) or (c)ounted physical stock?", "d").lower()
                delta_arg = None
                counted_arg = None
                if mode.startswith("c"):
                    counted_arg = _prompt("Counted physical stock quantity")
                else:
                    delta_arg = _prompt("Quantity change (e.g. +3 or -2)")
                reason = _prompt("Adjustment reason / audit note")
                rel_raw = _prompt("Related movement ID (optional)", "")
                when = _prompt("Date/time ISO (leave blank for now)", "") or None
                mv = service.adjust_stock(
                    sku,
                    quantity_delta=delta_arg,  # type: ignore[arg-type]
                    counted_quantity=counted_arg,  # type: ignore[arg-type]
                    reason=reason,
                    related_movement_id=rel_raw or None,  # type: ignore[arg-type]
                    movement_at=when,
                )
                product = service.get_product(sku)
                sign = "+" if mv.movement_type.value == "IN" else "-"
                print(
                    f"[OK] Recorded traceable adjustment #{mv.id} ({mv.movement_type.value} "
                    f"{sign}{mv.quantity}) for '{mv.sku}'. Current stock: {product.current_stock}"
                )
                if product.is_low_stock:
                    print(
                        f"[ALERT] '{product.sku}' is at/below reorder level "
                        f"({product.current_stock} <= {product.reorder_level})!"
                    )

            elif choice == "9":
                sku_filter = _prompt("Filter by SKU (leave blank for all)", "")
                sku_arg = sku_filter or None
                adj_only = _prompt("Adjustments only? (y/n)", "n").lower() == "y"
                limit_str = _prompt("Max rows to display", "25")
                limit_val = int(limit_str) if limit_str else 25
                movements = service.list_movements(
                    sku=sku_arg, limit=limit_val, adjustments_only=adj_only
                )
                print_movements_table(movements)

            elif choice == "10":
                low_items = service.get_low_stock_report()
                print_products_table(low_items, title="Low-Stock Warning Report")

            elif choice == "11":
                target_date = _prompt("Date (YYYY-MM-DD)", date.today().isoformat())
                summary = service.get_daily_movement_summary(target_date)
                print(f"\n=== Daily Movement Summary ({summary.summary_date}) ===")
                print(
                    f"Transactions: {summary.transaction_count} | "
                    f"Total Received (IN): {summary.total_received} | "
                    f"Total Issued (OUT): {summary.total_issued} | "
                    f"Net Change: {summary.net_change:+d}"
                )
                if summary.items:
                    print(
                        f"\n{'SKU':<12} {'Product':<28} {'IN':>6} {'OUT':>6} {'Net':>6} {'Txns':>6}"
                    )
                    print("-" * 68)
                    for item in summary.items:
                        print(
                            f"{_truncate(item.sku, 12):<12} "
                            f"{_truncate(item.product_name, 28):<28} "
                            f"{item.total_in:>6d} "
                            f"{item.total_out:>6d} "
                            f"{item.net_change:>+6d} "
                            f"{item.transaction_count:>6d}"
                        )
                else:
                    print("  No stock movements recorded on this date.")

            elif choice == "12":
                default_csv = str(Path("reports") / "stock_report.csv")
                out_path = _prompt("Output CSV path", default_csv)
                include_inactive = _prompt("Include deactivated products? (y/n)", "n").lower() == "y"
                saved = service.export_stock_report_csv(out_path, include_inactive=include_inactive)
                print(f"[OK] Stock report exported to: {saved}")

            elif choice == "13":
                days = int(_prompt("Lookback window in days", "28"))
                weeks = float(_prompt("Target weeks of stock cover", "2"))
                suggestions = service.get_reorder_suggestions(
                    lookback_days=days, target_weeks_cover=weeks
                )
                print_reorder_suggestions(suggestions, days, weeks)

            elif choice == "14":
                users = service.list_users()
                print("\nRegistered Users:")
                for u in users:
                    print(f"  - {u.username} ({u.role.value}) - {u.full_name}")
                sub = _prompt("Action: (s)witch user or (c)reate user", "s").lower()
                if sub.startswith("c"):
                    uname = _prompt("New username")
                    fname = _prompt("Full name")
                    role = _prompt("Role (ADMIN/STAFF)", "STAFF")
                    created_u = service.create_user(uname, fname, role)
                    print(f"[OK] Created user '{created_u.username}' ({created_u.role.value}).")
                else:
                    uname = _prompt("Username to switch to", "staff")
                    switched = service.switch_user(uname)
                    print(f"[OK] Switched active user to '{switched.username}' ({switched.role.value}).")

            elif choice == "0":
                print("Goodbye! All data has been safely persisted to SQLite.")
                return 0

            else:
                print("[ERROR] Please choose a valid option from 0 to 14.")

        except ValueError as exc:
            print(f"[ERROR] Invalid numeric or formatted input: {exc}")
        except InventoryError as exc:
            print(f"[ERROR] {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting Inventory System.")
            return 0


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser supporting interactive and command modes."""
    parser = argparse.ArgumentParser(
        description="Inventory & Stock Control System for Electronics Retail"
    )
    parser.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="Path to SQLite database file (default: data/inventory.db)",
    )
    parser.add_argument(
        "--user",
        default="admin",
        help="Active username for role-based permissions (default: admin)",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch the Tkinter desktop application window",
    )

    sub = parser.add_subparsers(dest="command")

    list_p = sub.add_parser("list", help="List products in catalogue")
    list_p.add_argument("--all", action="store_true", help="Include deactivated products")

    search_p = sub.add_parser("search", help="Search products by SKU, name, or category")
    search_p.add_argument("query", help="Search keyword")
    search_p.add_argument("--all", action="store_true", help="Include deactivated products")

    sub.add_parser("low-stock", help="Show products at or below reorder level")

    summary_p = sub.add_parser("daily-summary", help="Show daily stock movement summary")
    summary_p.add_argument("--date", default=None, help="Date YYYY-MM-DD (default: today)")

    export_p = sub.add_parser("export", help="Export current stock report to CSV")
    export_p.add_argument(
        "--out", default="reports/stock_report.csv", help="Destination CSV path"
    )
    export_p.add_argument("--all", action="store_true", help="Include deactivated products")

    add_p = sub.add_parser("add", help="Add a new product")
    add_p.add_argument("--sku", required=True, help="Unique product SKU")
    add_p.add_argument("--name", required=True, help="Product name")
    add_p.add_argument("--category", required=True, help="Product category")
    add_p.add_argument("--price", required=True, help="Positive unit price")
    add_p.add_argument("--reorder", default="0", help="Reorder level (default: 0)")
    add_p.add_argument("--initial", default="0", help="Opening stock quantity (default: 0)")

    edit_p = sub.add_parser("edit", help="Edit an existing product")
    edit_p.add_argument("sku", help="Existing product SKU")
    edit_p.add_argument("--new-sku", default=None, help="Replacement SKU")
    edit_p.add_argument("--name", default=None, help="Updated product name")
    edit_p.add_argument("--category", default=None, help="Updated category")
    edit_p.add_argument("--price", default=None, help="Updated unit price")
    edit_p.add_argument("--reorder", default=None, help="Updated reorder level")

    deact_p = sub.add_parser("deactivate", help="Deactivate a product")
    deact_p.add_argument("sku", help="Product SKU")

    react_p = sub.add_parser("reactivate", help="Reactivate a product")
    react_p.add_argument("sku", help="Product SKU")

    recv_p = sub.add_parser("receive", help="Record stock received (IN)")
    recv_p.add_argument("sku", help="Product SKU")
    recv_p.add_argument("quantity", help="Positive integer quantity received")
    recv_p.add_argument("--ref", required=True, help="Reference or reason")
    recv_p.add_argument("--at", default=None, help="Optional ISO-8601 timestamp")

    issue_p = sub.add_parser("issue", help="Record stock issued (OUT)")
    issue_p.add_argument("sku", help="Product SKU")
    issue_p.add_argument("quantity", help="Positive integer quantity issued")
    issue_p.add_argument("--ref", required=True, help="Reference or reason")
    issue_p.add_argument("--at", default=None, help="Optional ISO-8601 timestamp")

    adj_p = sub.add_parser("adjust", help="Record a traceable stock adjustment")
    adj_p.add_argument("sku", help="Product SKU")
    adj_group = adj_p.add_mutually_exclusive_group(required=True)
    adj_group.add_argument("--delta", default=None, help="Non-zero adjustment (+/- integer)")
    adj_group.add_argument("--counted", default=None, help="Counted physical stock (>= 0)")
    adj_p.add_argument("--reason", required=True, help="Traceable reason for adjustment")
    adj_p.add_argument("--ref-movement", default=None, help="Optional movement ID being corrected")
    adj_p.add_argument("--at", default=None, help="Optional ISO-8601 timestamp")

    mov_p = sub.add_parser("movements", help="View immutable stock movement history")
    mov_p.add_argument("--sku", default=None, help="Filter by product SKU")
    mov_p.add_argument("--type", default=None, help="Filter by movement type (IN/OUT)")
    mov_p.add_argument("--limit", default="50", help="Maximum rows to display")
    mov_p.add_argument(
        "--adjustments-only", action="store_true", help="Show only traceable adjustments"
    )

    reord_p = sub.add_parser(
        "reorder-suggestions", help="Suggest reorder quantities from weekly sales"
    )
    reord_p.add_argument("--days", type=int, default=28, help="Lookback window in days")
    reord_p.add_argument(
        "--weeks", type=float, default=2.0, help="Target weeks of stock cover"
    )
    reord_p.add_argument(
        "--only-recommended",
        action="store_true",
        help="Show only items with suggested_order_qty > 0",
    )

    return parser


def run_cli(argv: Optional[Sequence[str]] = None) -> int:
    """Entry point for CLI execution."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.gui:
        from inventory_system.gui import run_gui

        return run_gui(db_path=args.db, default_actor=args.user)
    service = InventoryService(db_path=args.db, default_actor="admin")
    try:
        if args.user != "admin":
            service.switch_user(args.user)

        if args.command is None:
            return _interactive_loop(service)

        if args.command == "list":
            print_products_table(service.list_products(include_inactive=args.all))
            return 0
        if args.command == "search":
            print_products_table(
                service.search_products(args.query, include_inactive=args.all),
                title=f"Search Results for '{args.query}'",
            )
            return 0
        if args.command == "low-stock":
            print_products_table(service.get_low_stock_report(), title="Low-Stock Report")
            return 0
        if args.command == "daily-summary":
            summary = service.get_daily_movement_summary(args.date)
            print(
                f"Daily Summary ({summary.summary_date}): "
                f"Txns={summary.transaction_count}, "
                f"IN={summary.total_received}, "
                f"OUT={summary.total_issued}, "
                f"Net={summary.net_change:+d}"
            )
            print_movements_table(summary.movements, title=f"Movements on {summary.summary_date}")
            return 0
        if args.command == "export":
            path = service.export_stock_report_csv(args.out, include_inactive=args.all)
            print(f"Exported CSV stock report to {path}")
            return 0
        if args.command == "add":
            created = service.add_product(
                sku=args.sku,
                name=args.name,
                category=args.category,
                unit_price=args.price,
                reorder_level=args.reorder,
                initial_stock=args.initial,
            )
            print(f"Added '{created.sku}' - {created.name} (Stock: {created.current_stock})")
            return 0
        if args.command == "edit":
            updated = service.update_product(
                sku=args.sku,
                new_sku=args.new_sku,
                name=args.name,
                category=args.category,
                unit_price=args.price,
                reorder_level=args.reorder,
            )
            print(f"Updated '{updated.sku}' - {updated.name}")
            return 0
        if args.command == "deactivate":
            updated = service.deactivate_product(args.sku)
            print(f"Deactivated '{updated.sku}'")
            return 0
        if args.command == "reactivate":
            updated = service.reactivate_product(args.sku)
            print(f"Reactivated '{updated.sku}'")
            return 0
        if args.command == "receive":
            mv = service.receive_stock(args.sku, args.quantity, args.ref, movement_at=args.at)
            print(
                f"Recorded IN +{mv.quantity} for '{mv.sku}' at {mv.movement_at} "
                f"(Stock: {service.get_stock_balance(mv.sku)})"
            )
            return 0
        if args.command == "issue":
            mv = service.issue_stock(args.sku, args.quantity, args.ref, movement_at=args.at)
            print(
                f"Recorded OUT -{mv.quantity} for '{mv.sku}' at {mv.movement_at} "
                f"(Stock: {service.get_stock_balance(mv.sku)})"
            )
            return 0
        if args.command == "adjust":
            mv = service.adjust_stock(
                args.sku,
                quantity_delta=args.delta,
                counted_quantity=args.counted,
                reason=args.reason,
                related_movement_id=args.ref_movement,
                movement_at=args.at,
            )
            sign = "+" if mv.movement_type.value == "IN" else "-"
            print(
                f"Recorded adjustment #{mv.id} ({mv.movement_type.value} {sign}{mv.quantity}) "
                f"for '{mv.sku}' (Stock: {service.get_stock_balance(mv.sku)})"
            )
            return 0
        if args.command == "movements":
            movements = service.list_movements(
                sku=args.sku,
                movement_type=args.type,
                limit=args.limit,
                adjustments_only=args.adjustments_only,
            )
            print_movements_table(movements)
            return 0
        if args.command == "reorder-suggestions":
            suggestions = service.get_reorder_suggestions(
                lookback_days=args.days,
                target_weeks_cover=args.weeks,
                only_recommended=args.only_recommended,
            )
            print_reorder_suggestions(suggestions, args.days, args.weeks)
            return 0

        parser.print_help()
        return 1
    except InventoryError as exc:
        print(f"[ERROR] {exc}")
        return 1
    finally:
        service.close()
