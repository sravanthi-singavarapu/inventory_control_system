# Test Cases & Acceptance Coverage

All automated tests run with Python's built-in `unittest` runner (`python -m unittest discover -s tests -v`).

## Automated Test Suite (22 / 22 Passing)

| # | Test Case | File | What It Verifies |
|---:|---|---|---|
| 1 | `test_acceptance_duplicate_sku_rejected` | `tests/test_inventory.py` | Duplicate SKUs (case-insensitive) raise `DuplicateSKUError` with clear message and do not insert duplicates. |
| 2 | `test_acceptance_receive_10_issue_3_leaves_7` | `tests/test_inventory.py` | Receiving 10 units (`IN`) and issuing 3 units (`OUT`) yields 7 units computed from the ledger. |
| 3 | `test_acceptance_oversell_blocked_and_stock_unchanged` | `tests/test_inventory.py` | Issuing more units than available raises `InsufficientStockError` and leaves stock & ledger unchanged. |
| 4 | `test_acceptance_low_stock_report_at_threshold` | `tests/test_inventory.py` | Low-stock report includes active products at (`<=`) reorder threshold and excludes healthy or deactivated items. |
| 5 | `test_acceptance_csv_export_headers_and_records` | `tests/test_inventory.py` | UTF-8 CSV export opens cleanly via `csv.DictReader` with expected headers, values, valuation, and status. |
| 6 | `test_validation_rejects_invalid_inputs` | `tests/test_inventory.py` | Rejects blank SKUs/names/references, non-positive prices, `NaN`, non-integer/negative quantities, booleans, and duplicate SKU edits. |
| 7 | `test_edit_search_and_deactivate_product` | `tests/test_inventory.py` | Supports updating metadata, searching across SKU/name/category, soft-deactivating, blocking movements on inactive items, and reactivating. |
| 8 | `test_unknown_product_raises_not_found` | `tests/test_inventory.py` | Looking up a missing SKU raises `ProductNotFoundError`. |
| 9 | `test_sqlite_persistence_across_reopen` | `tests/test_inventory.py` | Closing and reopening SQLite retains products, edits, adjustments, balances, and movement history. |
| 10 | `test_traceable_stock_adjustments_and_validation` | `tests/test_inventory.py` | Append-only delta & physical-count adjustments record `is_adjustment=True`, link `related_movement_id`, and block overselling. |
| 11 | `test_legacy_sqlite_migration_retains_existing_records` | `tests/test_inventory.py` | Pre-upgrade SQLite databases migrate traceability columns idempotently without losing existing rows. |
| 12 | `test_cli_subcommands_persistence` | `tests/test_inventory.py` | CLI subcommands (`add`, `issue`, `adjust`, `movements`, `export`) persist across runs and return exit code `1` on errors. |
| 13 | `test_historical_movements_cannot_be_overwritten_or_deleted` | `tests/test_inventory.py` | SQLite triggers abort `UPDATE` and `DELETE` on `stock_movements`; `ON DELETE RESTRICT` blocks deleting referenced products. |
| 14 | `test_concurrent_issue_prevents_overselling` | `tests/test_inventory.py` | 5 concurrent threads attempting to issue 2 units from 5 available succeed twice (`4` issued, `1` remaining) via `BEGIN IMMEDIATE`. |
| 15 | `test_daily_movement_summary` | `tests/test_inventory.py` | Daily summary aggregates total `IN`, total `OUT`, net change, transaction count, and per-SKU breakdown for a target date. |
| 16 | `test_user_roles_rbac_admin_vs_staff` | `tests/test_inventory.py` | `STAFF` can receive/issue stock and run reports; `ADMIN` owns catalog and user creation (`PermissionDeniedError` otherwise). |
| 17 | `test_reorder_suggestions_from_weekly_sales` | `tests/test_inventory.py` | Reorder recommendation computes average weekly sales (excluding adjustment write-offs) and suggested order quantity & cost. |
| 18 | `test_product_lookup_stock_updates_and_reports` | `tests/test_api.py` | End-to-end HTTP tests for product creation, duplicate `409`, RBAC `403`, receive/issue `201`, oversell `400`, low-stock, and CSV export. |
| 19 | `test_business_rules_adjustments_validation_and_persistence` | `tests/test_api.py` | Rejects JSON booleans (`422`), validates `PATCH`, tests `/stock/adjust`, `/daily-summary`, `/reorder-suggestions`, `/deactivate`, and DB reopen persistence. |
| 20 | `test_web_ui_static_assets_health_users_and_autoseed` | `tests/test_api.py` | Verifies HTML web dashboard (`/`), static CSS/JS assets, `/health`, `/users` RBAC, and `auto_seed=True` on fresh DBs. |
| 21 | `test_gui_populates_catalogue_movements_reports_and_persists` | `tests/test_gui.py` | Verifies Tkinter desktop GUI KPIs, search, all 5 tabs, and SQLite persistence across window close/reopen. |
| 22 | `test_form_dialog_surfaces_validation_errors_without_closing` | `tests/test_gui.py` | Verifies modal desktop forms display inline validation errors without discarding user input. |
