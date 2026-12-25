# Inventory & Stock Control System

A Python + SQLite inventory and stock control application built for a small electronics retailer to eliminate spreadsheet delays, prevent overselling, maintain an immutable stock movement audit trail, and alert staff when products run low.

---

## Key Features

### Core Scope
- **Product Catalogue Management**: Add, edit, view, search (by SKU, name, or category), and soft-deactivate/reactivate products (`sku`, `name`, `category`, `unit_price`, `reorder_level`).
- **Immutable Stock Movement Ledger & Traceable Adjustments**: Record stock receipts (`IN`), stock issues (`OUT`), and traceable stock adjustments (`adjust_stock` / `POST /stock/adjust`) with quantity, ISO-8601 timestamp, movement type, user attribution, optional `related_movement_id`, and reference/reason. SQLite triggers block silent `UPDATE` or `DELETE` operations on historical movements.
- **Ledger-Derived Stock & Oversell Prevention**: Current stock balances are computed directly from recorded movements inside atomic `BEGIN IMMEDIATE` SQLite transactions. Any issue request exceeding available stock is blocked and leaves stock unchanged.
- **Reports & CSV Export**:
  - **Low-Stock Warning Report**: Lists active items at or below their reorder threshold (`current_stock <= reorder_level`).
  - **Daily Movement Summary**: Summarizes total units received, issued, net change, and per-item totals for any calendar date.
  - **CSV Export**: Generates clean UTF-8 CSV reports (`reports/stock_report.csv`).
- **Automatic Persistence**: SQLite database auto-initializes from `schema.sql` on first launch and retains all data across restarts.

### Optional Stretch Goals Included
1. **Role-Based Access Control (Admin & Staff)**:
   - `admin` (`ADMIN`): Full access — add/edit/deactivate/reactivate products, manage users, record movements, view reports, export CSV.
   - `staff` (`STAFF`): Operational access — search/view products, receive/issue stock, run reports, export CSV (blocked from altering product definitions or user accounts).
2. **Reorder Suggestions Based on Average Weekly Sales**:
   - Computes sales velocity (non-adjustment `OUT` movements) over a configurable lookback window (default 28 days) and recommends order quantities (`reorder_level + ceil(avg_weekly_sales * target_weeks_cover) - current_stock`) to keep safety stock above the reorder threshold.
3. **Web Application & FastAPI REST Endpoint (`api.py` + `web/`)**:
   - Browser dashboard served at `/` (with Product Catalogue, Stock Movements, Low-Stock Report, Daily Summary, Reorder Suggestions, User Switcher, and CSV Export), interactive Swagger docs at `/docs`, and `/health` check for cloud hosting (`Procfile` + `railway.toml`).

---

## Project Structure

```text
inventory_control_system/
├── inventory_system/
│   ├── __init__.py       # Public package exports
│   ├── exceptions.py     # Domain exceptions (ValidationError, InsufficientStockError, etc.)
│   ├── models.py         # OOP dataclasses and enums (Product, StockMovement, UserRole, ...)
│   ├── database.py       # SQLite manager, auto-setup, and BEGIN IMMEDIATE transactions
│   ├── validators.py     # Strict input validation helpers
│   ├── repository.py     # Parameterized SQLite queries and ledger aggregation
│   ├── service.py        # Business rules, RBAC enforcement, CSV export, reorder analytics
│   ├── cli.py            # Interactive menu + subcommand CLI
│   └── gui.py            # Tkinter desktop GUI application
├── tests/
│   ├── test_inventory.py # Core unit, validation, concurrency, persistence, and acceptance tests
│   ├── test_api.py       # FastAPI & web UI endpoint tests
│   └── test_gui.py       # Tkinter desktop application tests
├── web/
│   ├── index.html        # Browser web application dashboard
│   ├── styles.css        # Responsive web dashboard styling
│   └── app.js            # Interactive web UI client
├── data/
│   └── inventory.db      # Sample SQLite database (auto-created/seeded)
├── reports/
│   └── stock_report.csv  # Generated sample CSV report
├── screenshots/          # Web dashboard & report UI screenshots
├── schema.sql            # Standalone SQLite schema, indexes, triggers, and stock view
├── seed_data.py          # Sample electronics catalogue and movement seeder
├── desktop_app.py        # Desktop GUI application entry point
├── Launch_Inventory_App.bat # One-click Windows desktop launcher
├── Launch_Web_App.bat    # One-click Windows web portal launcher (http://127.0.0.1:8050)
├── main.py               # Application CLI entry point (supports --gui)
├── api.py                # Web UI & FastAPI REST API entry point
├── Procfile              # Cloud process startup definition
├── railway.toml          # Railway deployment configuration
├── requirements.txt      # Dependencies for the web app & FastAPI endpoint
├── TEST_CASES.md         # Automated test case matrix
└── README.md             # Project documentation
```

---

## Quick Start

### 1. Open as a Desktop Application (Recommended)
The desktop app uses Python 3.10+ standard library only (`tkinter` + `sqlite3`, no `pip install` required):

- **Windows one-click**: Double-click `Launch_Inventory_App.bat` inside the `inventory_control_system` folder.
- **Command line**:
  ```powershell
  python desktop_app.py
  ```
  *(or `python main.py --gui`)*

### 2. Populate / Reset Sample Data
```powershell
python seed_data.py --reset
```
This creates `data/inventory.db` from `schema.sql`, inserts 10 sample electronics products with multi-day receipts/sales, and generates `reports/stock_report.csv`.

### 3. Run the Interactive Console / CLI Application
```powershell
python main.py
```
Or run quick one-off CLI commands:
```powershell
python main.py list
python main.py search "Audio"
python main.py movements --limit 10
python main.py low-stock
python main.py daily-summary
python main.py reorder-suggestions --only-recommended
python main.py export --out reports/stock_report.csv
```
Full CLI subcommands: `list`, `search`, `add`, `edit`, `deactivate`, `reactivate`, `receive`, `issue`, `adjust`, `movements`, `low-stock`, `daily-summary`, `reorder-suggestions`, `export`.

### 4. Run the Web Application & FastAPI Server
- **Windows one-click**: Double-click `Launch_Web_App.bat` (auto-installs dependencies if needed, initializes SQLite, and opens `http://127.0.0.1:8050`).
- **Manual terminal run**:
  ```powershell
  pip install -r requirements.txt
  uvicorn api:app --host 127.0.0.1 --port 8050
  ```
  Open `http://127.0.0.1:8050/` for the full web application, or `http://127.0.0.1:8050/docs` for Swagger API docs. Deploy to Railway directly using the included `railway.toml` and `Procfile` for a public HTTPS URL.

### 5. Run Automated Tests
```powershell
python -m unittest discover -s tests -v
```

---

## Acceptance Criteria Verification
- **Duplicate SKU rejected**: Enforced by `UNIQUE COLLATE NOCASE` constraint and `DuplicateSKUError`.
- **Receive 10, issue 3 -> 7 available**: Computed from immutable `stock_movements` ledger (`v_product_stock`).
- **Oversell blocked**: `issue_stock` executes inside `BEGIN IMMEDIATE` and raises `InsufficientStockError` if `quantity > available`.
- **Low-stock report**: Queries active products where `current_stock <= reorder_level`.
- **CSV export**: Verified with UTF-8 `csv.DictReader` headings (`SKU, Name, Category, Unit Price, Current Stock, Reorder Level, Stock Value, Status, Active`) and values.
