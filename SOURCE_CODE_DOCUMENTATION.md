# Inventory & Stock Control System — Full Source Code Documentation

## 1. Project Overview
A Python + SQLite inventory and stock control application built for a small electronics retailer to maintain an accurate product catalogue, record an immutable stock movement ledger, prevent negative stock balances, generate low-stock and daily summaries, recommend reorders from sales velocity, and export UTF-8 CSV stock reports.

### Delivery Interfaces
- **Desktop GUI (`desktop_app.py` / `Launch_Inventory_App.bat`)**: Built with Python's standard `tkinter` (`ttk`) library — zero external dependencies required.
- **Interactive & Subcommand CLI (`main.py`)**: Menu-driven console interface plus scriptable subcommands.
- **Optional REST API (`api.py`)**: FastAPI HTTP endpoints with interactive Swagger documentation at `/docs`.

---

## 2. Architecture & Component Flow

```mermaid
flowchart TD
    GUI["Tkinter Desktop GUI (gui.py)"] --> Service["InventoryService (service.py)"]
    CLI["Interactive & Subcommand CLI (cli.py)"] --> Service
    API["FastAPI REST API (api.py)"] --> Service
    Service --> Validators["Input Validators (validators.py)"]
    Service --> Repo["InventoryRepository (repository.py)"]
    Service --> DB["DatabaseManager (database.py)"]
    Repo --> DB
    DB --> SQLite["SQLite (data/inventory.db + schema.sql)"]
```

### Implemented Scope, Business Rules & Stretch Goals
- **Product Catalogue**: Add, edit, view, search (by SKU, name, or category), and soft-deactivate/reactivate products (`sku`, `name`, `category`, `unit_price`, `reorder_level`).
- **Stock Movements & Traceable Adjustments**: Record receipts (`IN`), issues (`OUT`), and traceable append-only adjustments (`adjust_stock`) with quantity, ISO-8601 date/time, user attribution, optional `related_movement_id`, and reference/reason.
- **Oversell & Immutability Protection**: Atomic `BEGIN IMMEDIATE` SQLite transactions compute available stock directly from recorded movements (`v_product_stock`) and block negative balances (`InsufficientStockError`). Database triggers (`trg_stock_movements_no_update`, `trg_stock_movements_no_delete`) block updates or deletes on historical ledger rows.
- **Reporting & Export**: Low-stock report (`current_stock <= reorder_level`), daily movement summary, average weekly sales reorder suggestions (excluding adjustment write-offs), and UTF-8 CSV export (`reports/stock_report.csv`).
- **Role-Based Access Control (RBAC)**: `ADMIN` owns product catalogue and user mutations; `STAFF` performs stock receipts, issues, adjustments, lookups, reports, and CSV exports.

---

## 3. Quick Start & Verification Commands

```powershell
# 1. Launch Desktop GUI (or double-click Launch_Inventory_App.bat)
python desktop_app.py

# 2. Launch Interactive CLI
python main.py

# 3. Populate / Reset Sample Data & Initial CSV Report
python seed_data.py --reset

# 4. Run Automated Test Suite (21 tests across core, CLI, API, and GUI)
python -m unittest discover -s tests -v

# 5. Optional FastAPI REST Server
pip install -r requirements.txt
uvicorn api:app --reload
```

---

## 4. Source Files Index

| # | File | Purpose | Lines |
|---:|---|---|---:|
| 1 | `requirements.txt` | Dependencies for the web app and FastAPI REST server. | 5 |
| 2 | `Procfile` | Cloud process startup command for web deployment. | 1 |
| 3 | `railway.toml` | Railway build, start command, and healthcheck configuration. | 9 |
| 4 | `schema.sql` | Standalone SQLite schema, indexes, immutability triggers, and stock view. | 85 |
| 5 | `Launch_Inventory_App.bat` | One-click Windows launcher for the desktop GUI. | 16 |
| 6 | `Launch_Web_App.bat` | One-click Windows launcher for the web portal (auto-setup + browser). | 57 |
| 7 | `TEST_CASES.md` | Automated test matrix and acceptance coverage summary. | 30 |
| 8 | `main.py` | CLI entry point (interactive menu, subcommands, and `--gui` flag). | 9 |
| 9 | `desktop_app.py` | Desktop GUI entry point with error dialog handling. | 42 |
| 10 | `api.py` | FastAPI REST API, web UI static mount, healthcheck, and auto-seeding. | 396 |
| 11 | `seed_data.py` | Sample electronics catalogue seeder and initial CSV exporter. | 132 |
| 12 | `web/index.html` | Responsive browser web application dashboard. | 251 |
| 13 | `web/styles.css` | Stylesheet for the browser web application UI. | 469 |
| 14 | `web/app.js` | Interactive browser client for catalogue, stock movements, and reports. | 689 |
| 15 | `inventory_system/__init__.py` | Public exports for the `inventory_system` package. | 41 |
| 16 | `inventory_system/exceptions.py` | Custom domain exception hierarchy (`InventoryError` subclasses). | 33 |
| 17 | `inventory_system/models.py` | Immutable OOP dataclasses and enums (`Product`, `StockMovement`, `User`, etc.). | 163 |
| 18 | `inventory_system/validators.py` | Centralized validation for SKUs, text, prices, integers, and ISO timestamps. | 140 |
| 19 | `inventory_system/database.py` | SQLite connection manager, auto-setup, idempotent migrations, and `BEGIN IMMEDIATE` transactions. | 155 |
| 20 | `inventory_system/repository.py` | Parameterized SQL queries for users, products, movements, and summaries. | 450 |
| 21 | `inventory_system/service.py` | Business rules, RBAC enforcement, stock adjustments, reorder suggestions, and CSV export. | 593 |
| 22 | `inventory_system/cli.py` | Menu-driven console UI and non-interactive CLI subcommand handlers. | 590 |
| 23 | `inventory_system/gui.py` | Tkinter desktop GUI (`InventoryDesktopApp`) across 5 operational tabs. | 960 |
| 24 | `tests/__init__.py` | Test package initializer. | 1 |
| 25 | `tests/test_inventory.py` | Acceptance, validation, persistence, concurrency, migration, CLI, and RBAC unit tests. | 553 |
| 26 | `tests/test_api.py` | End-to-end FastAPI & web UI endpoint tests via `TestClient`. | 312 |
| 27 | `tests/test_gui.py` | Tkinter desktop GUI state, dialog validation, and persistence tests. | 102 |

---

## 5. Complete Source Code Listings

### 5.1 `requirements.txt`

Dependencies for the web app and FastAPI REST server.

```text
# Core application and unit tests require Python 3.10+ standard library only.
# Optional dependencies below power the FastAPI REST endpoint (api.py):
fastapi>=0.115.0
uvicorn>=0.30.0
httpx>=0.27.0
```

### 5.2 `Procfile`

Cloud process startup command for web deployment.

```text
web: sh -c 'INVENTORY_AUTO_SEED=1 exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}'
```

### 5.3 `railway.toml`

Railway build, start command, and healthcheck configuration.

```toml
[build]
builder = "RAILPACK"

[deploy]
startCommand = "sh -c 'INVENTORY_AUTO_SEED=1 exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}'"
healthcheckPath = "/health"
healthcheckTimeout = 60
restartPolicyType = "ON_FAILURE"
restartPolicyMaxRetries = 5
```

### 5.4 `schema.sql`

Standalone SQLite schema, indexes, immutability triggers, and stock view.

```sql
-- Inventory & Stock Control System - SQLite Schema
-- Automatically executed on initial database setup, or runnable standalone.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    role TEXT NOT NULL CHECK (role IN ('ADMIN', 'STAFF')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK (length(trim(sku)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    unit_price REAL NOT NULL CHECK (unit_price > 0),
    reorder_level INTEGER NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL CHECK (movement_type IN ('IN', 'OUT')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    movement_at TEXT NOT NULL,
    reference TEXT NOT NULL CHECK (length(trim(reference)) > 0),
    performed_by TEXT NOT NULL DEFAULT 'system' CHECK (length(trim(performed_by)) > 0),
    is_adjustment INTEGER NOT NULL DEFAULT 0 CHECK (is_adjustment IN (0, 1)),
    related_movement_id INTEGER REFERENCES stock_movements(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now', 'localtime')),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_movements_product_id ON stock_movements(product_id);
CREATE INDEX IF NOT EXISTS idx_movements_at ON stock_movements(movement_at);
CREATE INDEX IF NOT EXISTS idx_movements_related_id ON stock_movements(related_movement_id);

-- Enforce append-only immutability of historical stock movements.
CREATE TRIGGER IF NOT EXISTS trg_stock_movements_no_update
BEFORE UPDATE ON stock_movements
BEGIN
    SELECT RAISE(ABORT, 'Historical stock movements are immutable and cannot be updated.');
END;

CREATE TRIGGER IF NOT EXISTS trg_stock_movements_no_delete
BEFORE DELETE ON stock_movements
BEGIN
    SELECT RAISE(ABORT, 'Historical stock movements are immutable and cannot be deleted.');
END;

-- View calculating real-time stock balance directly from recorded movements.
CREATE VIEW IF NOT EXISTS v_product_stock AS
SELECT
    p.id,
    p.sku,
    p.name,
    p.category,
    p.unit_price,
    p.reorder_level,
    p.is_active,
    p.created_at,
    p.updated_at,
    COALESCE(
        SUM(
            CASE
                WHEN m.movement_type = 'IN' THEN m.quantity
                WHEN m.movement_type = 'OUT' THEN -m.quantity
                ELSE 0
            END
        ),
        0
    ) AS current_stock
FROM products p
LEFT JOIN stock_movements m ON m.product_id = p.id
GROUP BY p.id;
```

### 5.5 `Launch_Inventory_App.bat`

One-click Windows launcher for the desktop GUI.

```bat
@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    start "" pythonw "%~dp0desktop_app.py"
    exit /b 0
)
where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    python "%~dp0desktop_app.py"
    exit /b %ERRORLEVEL%
)
echo Python 3.10 or newer was not found on PATH.
echo Please install Python from https://www.python.org/downloads/ and try again.
pause
exit /b 1
```

### 5.6 `Launch_Web_App.bat`

One-click Windows launcher for the web portal (auto-setup + browser).

```bat
@echo off
setlocal
cd /d "%~dp0"

echo ===================================================
echo   Inventory ^& Stock Control System - Web Launcher
echo ===================================================

set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        where py >nul 2>nul
        if errorlevel 1 (
            echo [ERROR] Python 3.10+ was not found on PATH.
            echo Install Python from https://www.python.org/downloads/ and enable "Add Python to PATH".
            pause
            exit /b 1
        )
        set "PY_CMD=py -3"
    )
)

%PY_CMD% -c "import fastapi, uvicorn, httpx" >nul 2>nul
if errorlevel 1 (
    echo Required web dependencies not found. Creating .venv and installing requirements...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    set "PY_CMD=.venv\Scripts\python.exe"
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies from requirements.txt.
        pause
        exit /b 1
    )
)

%PY_CMD% seed_data.py
if errorlevel 1 (
    echo [ERROR] Database initialization failed.
    pause
    exit /b 1
)

echo Launching Web Portal at http://127.0.0.1:8050 ...
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8050"
%PY_CMD% -m uvicorn api:app --host 127.0.0.1 --port 8050
if errorlevel 1 (
    echo [ERROR] Web server exited with an error.
    pause
)
```

### 5.7 `TEST_CASES.md`

Automated test matrix and acceptance coverage summary.

```markdown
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
```

### 5.8 `main.py`

CLI entry point (interactive menu, subcommands, and `--gui` flag).

```python
"""Main entry point for the Inventory & Stock Control System."""

import sys

from inventory_system.cli import run_cli


if __name__ == "__main__":
    sys.exit(run_cli())
```

### 5.9 `desktop_app.py`

Desktop GUI entry point with error dialog handling.

```python
"""Desktop GUI entry point for the Inventory & Stock Control System."""

from __future__ import annotations

import argparse
import sys
import tkinter as tk
from tkinter import messagebox
from typing import Optional, Sequence

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.gui import run_gui


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Launch the Tkinter desktop application."""
    parser = argparse.ArgumentParser(
        description="Inventory & Stock Control System (Desktop Application)"
    )
    parser.add_argument(
        "--db",
        default=str(DEFAULT_DB_PATH),
        help="Path to SQLite database file (default: data/inventory.db)",
    )
    parser.add_argument(
        "--user",
        default="admin",
        help="Initial active user (default: admin)",
    )
    args = parser.parse_args(argv)
    return run_gui(db_path=args.db, default_actor=args.user)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Application Startup Error", str(exc))
        root.destroy()
        sys.exit(1)
```

### 5.10 `api.py`

FastAPI REST API, web UI static mount, healthcheck, and auto-seeding.

```python
"""Optional FastAPI REST API for product lookup, stock updates, and reports."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import asdict
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Any, Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, BeforeValidator, Field
from starlette.background import BackgroundTask

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.exceptions import (
    DuplicateSKUError,
    InactiveProductError,
    InsufficientStockError,
    InventoryError,
    PermissionDeniedError,
    ProductNotFoundError,
    ValidationError,
)
from inventory_system.service import InventoryService
from seed_data import populate_sample_data

WEB_DIR = Path(__file__).resolve().parent / "web"


def _reject_bool(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError("Boolean values are not allowed for numeric fields.")
    return value


NonBoolInt = Annotated[int, BeforeValidator(_reject_bool)]
NonBoolFloat = Annotated[float, BeforeValidator(_reject_bool)]


class ProductCreateRequest(BaseModel):
    sku: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    unit_price: NonBoolFloat = Field(..., gt=0)
    reorder_level: NonBoolInt = Field(0, ge=0)
    initial_stock: NonBoolInt = Field(0, ge=0)


class ProductUpdateRequest(BaseModel):
    new_sku: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    unit_price: Optional[NonBoolFloat] = None
    reorder_level: Optional[NonBoolInt] = None


class StockMovementRequest(BaseModel):
    sku: str = Field(..., min_length=1)
    quantity: NonBoolInt = Field(..., gt=0)
    reference: str = Field(..., min_length=1)
    movement_at: Optional[str] = None


class StockAdjustmentRequest(BaseModel):
    sku: str = Field(..., min_length=1)
    quantity_delta: Optional[NonBoolInt] = None
    counted_quantity: Optional[NonBoolInt] = Field(None, ge=0)
    reason: str = Field(..., min_length=1)
    related_movement_id: Optional[NonBoolInt] = Field(None, gt=0)
    movement_at: Optional[str] = None


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=1)
    full_name: str = Field(..., min_length=1)
    role: str = Field("STAFF", min_length=1)


def _raise_http_error(exc: InventoryError) -> None:
    if isinstance(exc, DuplicateSKUError):
        raise HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, ProductNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, PermissionDeniedError):
        raise HTTPException(status_code=403, detail=str(exc))
    if isinstance(exc, (InsufficientStockError, InactiveProductError, ValidationError)):
        raise HTTPException(status_code=400, detail=str(exc))
    raise HTTPException(status_code=500, detail=str(exc))


def _serialize_product(p) -> dict:
    data = asdict(p)
    data["is_low_stock"] = p.is_low_stock
    data["stock_status"] = p.stock_status
    data["stock_value"] = p.stock_value
    return data


def create_app(
    db_path: Optional[str | Path] = None,
    auto_seed: Optional[bool] = None,
) -> FastAPI:
    """Create and configure a FastAPI app bound to the given SQLite database."""
    resolved_db = db_path or os.environ.get("INVENTORY_DB_PATH") or DEFAULT_DB_PATH
    service = InventoryService(db_path=resolved_db)
    should_seed = (
        os.environ.get("INVENTORY_AUTO_SEED", "0") == "1"
        if auto_seed is None
        else auto_seed
    )
    if should_seed and not service.list_products(include_inactive=True):
        populate_sample_data(service)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        service.close()

    app = FastAPI(
        title="Electronics Retail Inventory & Stock Control API",
        version="1.0.0",
        description="Web UI and REST API for managing product catalog, stock ledger, and inventory reports.",
        lifespan=lifespan,
    )
    app.state.service = service

    if WEB_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/", response_model=None)
    def home():
        index_file = WEB_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file, media_type="text/html")
        return JSONResponse(
            {
                "service": "Inventory & Stock Control API",
                "docs_url": "/docs",
                "active_products": len(service.list_products(include_inactive=False)),
            }
        )

    @app.get("/health")
    def health() -> dict:
        try:
            return {
                "status": "ok",
                "service": "Inventory & Stock Control API",
                "docs_url": "/docs",
                "active_products": len(service.list_products(include_inactive=False)),
            }
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/users")
    def list_users() -> list[dict]:
        try:
            return [asdict(u) for u in service.list_users()]
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/users", status_code=201)
    def create_user(
        payload: UserCreateRequest,
        x_actor: str = Header("admin", alias="X-Actor"),
    ) -> dict:
        try:
            user = service.create_user(
                username=payload.username,
                full_name=payload.full_name,
                role=payload.role,
                actor=x_actor,
            )
            return asdict(user)
        except InventoryError as exc:
            _raise_http_error(exc)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/products")
    def list_or_search_products(
        q: Optional[str] = Query(None, description="Search by SKU, name, or category"),
        include_inactive: bool = False,
    ) -> list[dict]:
        try:
            products = (
                service.search_products(q, include_inactive=include_inactive)
                if q
                else service.list_products(include_inactive=include_inactive)
            )
            return [_serialize_product(p) for p in products]
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/products/{sku}")
    def get_product(sku: str) -> dict:
        try:
            return _serialize_product(service.get_product(sku))
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/products", status_code=201)
    def create_product(
        payload: ProductCreateRequest,
        x_actor: str = Header("admin", alias="X-Actor"),
    ) -> dict:
        try:
            product = service.add_product(
                sku=payload.sku,
                name=payload.name,
                category=payload.category,
                unit_price=payload.unit_price,
                reorder_level=payload.reorder_level,
                initial_stock=payload.initial_stock,
                actor=x_actor,
            )
            return _serialize_product(product)
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.patch("/products/{sku}")
    def update_product(
        sku: str,
        payload: ProductUpdateRequest,
        x_actor: str = Header("admin", alias="X-Actor"),
    ) -> dict:
        try:
            product = service.update_product(
                sku=sku,
                new_sku=payload.new_sku,
                name=payload.name,
                category=payload.category,
                unit_price=payload.unit_price,
                reorder_level=payload.reorder_level,
                actor=x_actor,
            )
            return _serialize_product(product)
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/products/{sku}/deactivate")
    def deactivate_product(
        sku: str, x_actor: str = Header("admin", alias="X-Actor")
    ) -> dict:
        try:
            return _serialize_product(service.deactivate_product(sku, actor=x_actor))
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/products/{sku}/reactivate")
    def reactivate_product(
        sku: str, x_actor: str = Header("admin", alias="X-Actor")
    ) -> dict:
        try:
            return _serialize_product(service.reactivate_product(sku, actor=x_actor))
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/stock/receive", status_code=201)
    def receive_stock(
        payload: StockMovementRequest,
        x_actor: str = Header("staff", alias="X-Actor"),
    ) -> dict:
        try:
            mv = service.receive_stock(
                sku=payload.sku,
                quantity=payload.quantity,
                reference=payload.reference,
                movement_at=payload.movement_at,
                actor=x_actor,
            )
            updated = service.get_product(payload.sku)
            return {
                "movement": asdict(mv),
                "current_stock": updated.current_stock,
            }
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/stock/issue", status_code=201)
    def issue_stock(
        payload: StockMovementRequest,
        x_actor: str = Header("staff", alias="X-Actor"),
    ) -> dict:
        try:
            mv = service.issue_stock(
                sku=payload.sku,
                quantity=payload.quantity,
                reference=payload.reference,
                movement_at=payload.movement_at,
                actor=x_actor,
            )
            updated = service.get_product(payload.sku)
            return {
                "movement": asdict(mv),
                "current_stock": updated.current_stock,
                "is_low_stock": updated.is_low_stock,
            }
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.post("/stock/adjust", status_code=201)
    def adjust_stock(
        payload: StockAdjustmentRequest,
        x_actor: str = Header("staff", alias="X-Actor"),
    ) -> dict:
        try:
            mv = service.adjust_stock(
                sku=payload.sku,
                quantity_delta=payload.quantity_delta,
                counted_quantity=payload.counted_quantity,
                reason=payload.reason,
                related_movement_id=payload.related_movement_id,
                movement_at=payload.movement_at,
                actor=x_actor,
            )
            updated = service.get_product(payload.sku)
            return {
                "movement": asdict(mv),
                "current_stock": updated.current_stock,
                "is_low_stock": updated.is_low_stock,
            }
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/movements")
    def list_movements(
        sku: Optional[str] = None,
        movement_type: Optional[str] = None,
        limit: Optional[int] = Query(50, gt=0),
        adjustments_only: bool = False,
    ) -> list[dict]:
        try:
            rows = service.list_movements(
                sku=sku,
                movement_type=movement_type,
                limit=limit,
                adjustments_only=adjustments_only,
            )
            return [asdict(m) for m in rows]
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/reports/low-stock")
    def low_stock_report() -> list[dict]:
        try:
            return [_serialize_product(p) for p in service.get_low_stock_report()]
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/reports/daily-summary")
    def daily_summary(summary_date: Optional[str] = Query(None, alias="date")) -> dict:
        try:
            return asdict(service.get_daily_movement_summary(summary_date))
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/reports/reorder-suggestions")
    def reorder_suggestions(
        lookback_days: int = Query(28, gt=0),
        target_weeks_cover: float = Query(2.0, gt=0),
        only_recommended: bool = False,
    ) -> list[dict]:
        try:
            rows = service.get_reorder_suggestions(
                lookback_days=lookback_days,
                target_weeks_cover=target_weeks_cover,
                only_recommended=only_recommended,
            )
            return [asdict(item) for item in rows]
        except InventoryError as exc:
            _raise_http_error(exc)

    @app.get("/reports/stock-csv")
    def download_stock_csv(include_inactive: bool = False) -> FileResponse:
        try:
            with NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
                tmp_path = Path(tmp.name)
            service.export_stock_report_csv(tmp_path, include_inactive=include_inactive)
            return FileResponse(
                path=tmp_path,
                media_type="text/csv",
                filename="stock_report.csv",
                background=BackgroundTask(tmp_path.unlink, missing_ok=True),
            )
        except InventoryError as exc:
            _raise_http_error(exc)

    return app


app = create_app()
```

### 5.11 `seed_data.py`

Sample electronics catalogue seeder and initial CSV exporter.

```python
"""Populate sample electronics retail inventory data and export an initial CSV report."""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.service import InventoryService

DEFAULT_REPORT_PATH = Path(__file__).resolve().parent / "reports" / "stock_report.csv"


def populate_sample_data(service: InventoryService) -> None:
    """Insert 10 sample electronics products and multi-day movements into an initialized database."""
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

        populate_sample_data(service)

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
```

### 5.12 `web/index.html`

Responsive browser web application dashboard.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Inventory &amp; Stock Control System</title>
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        <h1>Inventory &amp; Stock Control System</h1>
        <p>Electronics retail catalogue, immutable stock ledger, low-stock alerts, and CSV reporting</p>
      </div>
      <div class="topbar-controls">
        <label class="actor-label" for="actorSelect">Active User:</label>
        <select id="actorSelect" aria-label="Active User"></select>
        <button id="newUserBtn" class="btn" type="button">+ New User [Admin]</button>
        <a id="exportCsvLink" class="btn" href="/reports/stock-csv" download="stock_report.csv">Export CSV</a>
        <a class="btn" href="/docs" target="_blank" rel="noopener">API Docs</a>
      </div>
    </header>

    <section class="kpi-grid" aria-label="Summary Metrics">
      <div class="kpi-card">
        <div class="kpi-title">Active Products</div>
        <div id="kpiProducts" class="kpi-value">0</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Total Units in Stock</div>
        <div id="kpiUnits" class="kpi-value">0</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-title">Inventory Valuation</div>
        <div id="kpiValue" class="kpi-value">$0.00</div>
      </div>
      <div id="kpiLowCard" class="kpi-card clickable" title="Open Low-Stock Report">
        <div class="kpi-title">Low-Stock Alerts</div>
        <div id="kpiLow" class="kpi-value alert">0</div>
      </div>
    </section>

    <nav class="tabs" role="tablist" aria-label="Views">
      <button class="tab-btn active" data-tab="catalogue" type="button">Product Catalogue</button>
      <button class="tab-btn" data-tab="movements" type="button">Stock Movements</button>
      <button class="tab-btn" data-tab="lowStock" type="button">Low-Stock Report</button>
      <button class="tab-btn" data-tab="dailySummary" type="button">Daily Summary</button>
      <button class="tab-btn" data-tab="reorder" type="button">Reorder Suggestions</button>
    </nav>

    <!-- Tab 1: Product Catalogue -->
    <section id="tab-catalogue" class="panel active">
      <div class="toolbar">
        <div class="toolbar-group">
          <input id="searchInput" type="text" placeholder="Search SKU, name, or category...">
          <label class="checkbox-label">
            <input id="includeInactiveChk" type="checkbox"> Include deactivated
          </label>
          <button id="searchBtn" class="btn" type="button">Search</button>
          <button id="clearSearchBtn" class="btn" type="button">Clear</button>
        </div>
        <div class="toolbar-group">
          <button id="addProductBtn" class="btn btn-primary" type="button">+ Add Product [Admin]</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Name</th>
              <th>Category</th>
              <th class="num">Unit Price</th>
              <th class="num">Stock</th>
              <th class="num">Reorder</th>
              <th class="num">Stock Value</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody id="catalogueBody"></tbody>
        </table>
      </div>
    </section>

    <!-- Tab 2: Stock Movements -->
    <section id="tab-movements" class="panel">
      <div class="toolbar">
        <div class="toolbar-group">
          <input id="movSkuFilter" type="text" placeholder="Filter by SKU...">
          <select id="movTypeFilter" aria-label="Movement Type">
            <option value="">All Types</option>
            <option value="IN">IN (Received)</option>
            <option value="OUT">OUT (Issued)</option>
          </select>
          <label class="checkbox-label">
            <input id="movAdjOnlyChk" type="checkbox"> Adjustments only
          </label>
          <input id="movLimitInput" type="number" min="1" value="100" style="width: 85px">
          <button id="movFilterBtn" class="btn" type="button">Apply</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="num">ID</th>
              <th>Date / Time</th>
              <th>SKU</th>
              <th>Product</th>
              <th>Type</th>
              <th class="num">Qty</th>
              <th>By</th>
              <th>Reference / Reason</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody id="movementsBody"></tbody>
        </table>
      </div>
    </section>

    <!-- Tab 3: Low-Stock Report -->
    <section id="tab-lowStock" class="panel">
      <div class="toolbar">
        <span class="actor-label">Active products whose stock balance is at or below their reorder level.</span>
        <button id="refreshLowBtn" class="btn" type="button">Refresh</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Name</th>
              <th>Category</th>
              <th class="num">Unit Price</th>
              <th class="num">Current Stock</th>
              <th class="num">Reorder Level</th>
              <th>Status</th>
              <th>Quick Restock</th>
            </tr>
          </thead>
          <tbody id="lowStockBody"></tbody>
        </table>
      </div>
    </section>

    <!-- Tab 4: Daily Movement Summary -->
    <section id="tab-dailySummary" class="panel">
      <div class="toolbar">
        <div class="toolbar-group">
          <label class="actor-label" for="dailyDateInput">Date:</label>
          <input id="dailyDateInput" type="date">
          <button id="loadDailyBtn" class="btn btn-primary" type="button">Load Summary</button>
        </div>
      </div>
      <div id="dailySummaryTotals" class="summary-strip"></div>
      <div class="section-subtitle">Per-Product Daily Breakdown</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Product</th>
              <th class="num">Received (IN)</th>
              <th class="num">Issued (OUT)</th>
              <th class="num">Net Change</th>
              <th class="num">Transactions</th>
            </tr>
          </thead>
          <tbody id="dailyItemsBody"></tbody>
        </table>
      </div>
      <div class="section-subtitle">Movements on Selected Date</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="num">ID</th>
              <th>Date / Time</th>
              <th>SKU</th>
              <th>Type</th>
              <th class="num">Qty</th>
              <th>By</th>
              <th>Reference / Reason</th>
            </tr>
          </thead>
          <tbody id="dailyMovementsBody"></tbody>
        </table>
      </div>
    </section>

    <!-- Tab 5: Reorder Suggestions -->
    <section id="tab-reorder" class="panel">
      <div class="toolbar">
        <div class="toolbar-group">
          <label class="actor-label" for="reordDaysInput">Lookback Days:</label>
          <input id="reordDaysInput" type="number" min="1" value="28" style="width: 85px">
          <label class="actor-label" for="reordWeeksInput">Target Weeks:</label>
          <input id="reordWeeksInput" type="number" min="0.5" step="0.5" value="2" style="width: 85px">
          <label class="checkbox-label">
            <input id="reordOnlyChk" type="checkbox"> Only recommended (&gt; 0)
          </label>
          <button id="calcReorderBtn" class="btn btn-primary" type="button">Calculate</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>SKU</th>
              <th>Product</th>
              <th>Category</th>
              <th class="num">Stock</th>
              <th class="num">Reorder</th>
              <th class="num">Sold (Window)</th>
              <th class="num">Avg / Wk</th>
              <th class="num">Target</th>
              <th class="num">Suggested Order</th>
              <th class="num">Est. Cost</th>
            </tr>
          </thead>
          <tbody id="reorderBody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <!-- Reusable Modal -->
  <div id="modalBackdrop" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal-card">
      <div class="modal-header">
        <h2 id="modalTitle">Modal</h2>
        <button id="modalCloseBtn" class="btn btn-sm" type="button">Close</button>
      </div>
      <form id="modalForm">
        <div id="modalFields" class="form-grid"></div>
        <div id="modalError" class="form-error"></div>
        <div class="modal-actions">
          <button id="modalCancelBtn" class="btn" type="button">Cancel</button>
          <button id="modalSubmitBtn" class="btn btn-primary" type="submit">Save</button>
        </div>
      </form>
    </div>
  </div>

  <div id="toast" class="toast" role="status"></div>
  <script src="/static/app.js"></script>
</body>
</html>
```

### 5.13 `web/styles.css`

Stylesheet for the browser web application UI.

```css
:root {
  --bg: #f4f6fb;
  --surface: #ffffff;
  --surface-alt: #f8fafc;
  --border: #e2e8f0;
  --text: #0f172a;
  --muted: #475569;
  --primary: #1d4ed8;
  --primary-hover: #1e40af;
  --success-bg: #dcfce7;
  --success-text: #166534;
  --warn-bg: #fef3c7;
  --warn-text: #92400e;
  --danger-bg: #fee2e2;
  --danger-text: #991b1b;
  --neutral-bg: #e2e8f0;
  --neutral-text: #334155;
  --adj-bg: #e0e7ff;
  --adj-text: #3730a3;
  --radius: 10px;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}

.app-shell {
  max-width: 1280px;
  margin: 0 auto;
  padding: 20px 20px 40px;
}

.topbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px 20px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

.brand h1 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text);
}

.brand p {
  margin: 2px 0 0;
  font-size: 0.875rem;
  color: var(--muted);
}

.topbar-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.actor-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--muted);
}

select,
input[type="text"],
input[type="number"],
input[type="date"] {
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 7px 10px;
  font-size: 0.875rem;
  background: var(--surface);
  color: var(--text);
}

select:focus,
input:focus {
  outline: 2px solid rgba(29, 78, 216, 0.2);
  border-color: var(--primary);
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  border-radius: 7px;
  padding: 7px 12px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
  transition: background 0.15s ease, border-color 0.15s ease;
}

.btn:hover {
  background: var(--surface-alt);
  border-color: #cbd5e1;
}

.btn-primary {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.btn-primary:hover {
  background: var(--primary-hover);
  border-color: var(--primary-hover);
}

.btn-sm {
  padding: 4px 8px;
  font-size: 0.78rem;
}

.btn-danger {
  color: var(--danger-text);
  border-color: #fecaca;
}

.btn-danger:hover {
  background: #fef2f2;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
  margin-top: 16px;
}

.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 14px 18px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}

.kpi-card.clickable {
  cursor: pointer;
}

.kpi-card.clickable:hover {
  border-color: #f59e0b;
}

.kpi-title {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.kpi-value {
  margin-top: 6px;
  font-size: 1.55rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.kpi-value.alert {
  color: #b45309;
}

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 18px;
}

.tab-btn {
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--muted);
  padding: 9px 15px;
  border-radius: 8px 8px 0 0;
  font-size: 0.88rem;
  font-weight: 600;
  cursor: pointer;
}

.tab-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.panel {
  display: none;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 0 var(--radius) var(--radius) var(--radius);
  padding: 16px 18px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

.panel.active {
  display: block;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}

.toolbar-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.checkbox-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.85rem;
  color: var(--muted);
  cursor: pointer;
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 8px;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
}

th,
td {
  padding: 9px 11px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  white-space: nowrap;
}

th {
  background: var(--surface-alt);
  color: var(--muted);
  font-weight: 600;
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.02em;
}

tr:last-child td {
  border-bottom: none;
}

tr:hover td {
  background: #f8fafc;
}

.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.mono {
  font-family: Consolas, 'Courier New', monospace;
  font-size: 0.82rem;
}

.wrap-cell {
  white-space: normal;
  min-width: 180px;
}

.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 700;
}

.badge-ok {
  background: var(--success-bg);
  color: var(--success-text);
}

.badge-low {
  background: var(--warn-bg);
  color: var(--warn-text);
}

.badge-out {
  background: var(--danger-bg);
  color: var(--danger-text);
}

.badge-inactive {
  background: var(--neutral-bg);
  color: var(--neutral-text);
}

.badge-adj {
  background: var(--adj-bg);
  color: var(--adj-text);
  margin-right: 4px;
}

.row-actions {
  display: flex;
  gap: 4px;
  flex-wrap: nowrap;
}

.empty-cell {
  text-align: center;
  color: var(--muted);
  padding: 24px;
}

.summary-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  padding: 10px 14px;
  background: var(--surface-alt);
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 14px;
  font-size: 0.88rem;
}

.section-subtitle {
  margin: 14px 0 8px;
  font-size: 0.95rem;
  font-weight: 700;
}

/* Modal */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.45);
  display: none;
  align-items: center;
  justify-content: center;
  padding: 16px;
  z-index: 50;
}

.modal-backdrop.open {
  display: flex;
}

.modal-card {
  width: 100%;
  max-width: 460px;
  background: var(--surface);
  border-radius: 12px;
  border: 1px solid var(--border);
  box-shadow: 0 20px 35px rgba(15, 23, 42, 0.2);
  padding: 18px 20px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.modal-header h2 {
  margin: 0;
  font-size: 1.08rem;
}

.form-grid {
  display: grid;
  gap: 10px;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.form-field label {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--muted);
}

.form-error {
  margin-top: 8px;
  padding: 8px 10px;
  border-radius: 6px;
  background: var(--danger-bg);
  color: var(--danger-text);
  font-size: 0.82rem;
  display: none;
}

.form-error.visible {
  display: block;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 14px;
}

/* Toast */
.toast {
  position: fixed;
  right: 20px;
  bottom: 20px;
  max-width: 380px;
  padding: 11px 16px;
  border-radius: 8px;
  color: #ffffff;
  background: #0f172a;
  box-shadow: 0 10px 25px rgba(15, 23, 42, 0.25);
  font-size: 0.86rem;
  font-weight: 500;
  display: none;
  z-index: 60;
}

.toast.show {
  display: block;
}

.toast.warn {
  background: #b45309;
}

.toast.error {
  background: #b91c1c;
}
```

### 5.14 `web/app.js`

Interactive browser client for catalogue, stock movements, and reports.

```javascript
(() => {
  "use strict";

  const state = {
    actor: "admin",
    products: [],
    movements: [],
    submitHandler: null,
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, variant = "info") {
    const toast = $("toast");
    toast.textContent = message;
    toast.className = `toast show ${variant}`;
    window.clearTimeout(showToast._timer);
    showToast._timer = window.setTimeout(() => {
      toast.className = "toast";
    }, 4200);
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      "X-Actor": state.actor,
      ...(options.headers || {}),
    };
    const response = await fetch(url, { ...options, headers });
    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const body = await response.json();
        if (typeof body.detail === "string") {
          detail = body.detail;
        } else if (Array.isArray(body.detail) && body.detail.length > 0) {
          detail = body.detail.map((e) => e.msg || JSON.stringify(e)).join("; ");
        }
      } catch (_) {
        // fallback to status message
      }
      throw new Error(detail);
    }
    return response.json();
  }

  function statusBadge(product) {
    if (!product.is_active) return '<span class="badge badge-inactive">INACTIVE</span>';
    if (product.stock_status === "OUT OF STOCK") {
      return '<span class="badge badge-out">OUT OF STOCK</span>';
    }
    if (product.stock_status === "LOW STOCK") {
      return '<span class="badge badge-low">LOW STOCK</span>';
    }
    return '<span class="badge badge-ok">OK</span>';
  }

  function movementBadge(mv) {
    if (mv.movement_type === "IN") {
      return '<span class="badge badge-ok">IN</span>';
    }
    return '<span class="badge badge-out">OUT</span>';
  }

  function openModal({ title, submitLabel = "Save", fields, onSubmit }) {
    $("modalTitle").textContent = title;
    $("modalSubmitBtn").textContent = submitLabel;
    const errorBox = $("modalError");
    errorBox.textContent = "";
    errorBox.classList.remove("visible");

    const container = $("modalFields");
    container.innerHTML = "";
    for (const f of fields) {
      const wrap = document.createElement("div");
      wrap.className = "form-field";
      const label = document.createElement("label");
      label.setAttribute("for", `fld_${f.name}`);
      label.textContent = f.label;
      wrap.appendChild(label);

      let input;
      if (f.type === "select") {
        input = document.createElement("select");
        for (const opt of f.options) {
          const option = document.createElement("option");
          option.value = opt.value;
          option.textContent = opt.label;
          if (opt.value === f.value) option.selected = true;
          input.appendChild(option);
        }
      } else {
        input = document.createElement("input");
        input.type = f.type || "text";
        if (f.step) input.step = f.step;
        if (f.placeholder) input.placeholder = f.placeholder;
        input.value = f.value ?? "";
      }
      input.id = `fld_${f.name}`;
      input.name = f.name;
      wrap.appendChild(input);
      container.appendChild(wrap);
    }

    state.submitHandler = onSubmit;
    $("modalBackdrop").classList.add("open");
    const firstInput = container.querySelector("input, select");
    if (firstInput) firstInput.focus();
  }

  function closeModal() {
    $("modalBackdrop").classList.remove("open");
    state.submitHandler = null;
  }

  async function loadUsers() {
    const users = await apiRequest("/users");
    const select = $("actorSelect");
    const activeUsers = users.filter((u) => u.is_active);
    if (!activeUsers.some((u) => u.username === state.actor) && activeUsers.length > 0) {
      state.actor = activeUsers[0].username;
    }
    select.innerHTML = activeUsers
      .map(
        (u) =>
          `<option value="${escapeHtml(u.username)}" ${
            u.username === state.actor ? "selected" : ""
          }>${escapeHtml(u.username)} (${escapeHtml(u.role)})</option>`
      )
      .join("");
  }

  async function loadKpisAndCatalogue() {
    const query = $("searchInput").value.trim();
    const includeInactive = $("includeInactiveChk").checked;
    $("exportCsvLink").href = `/reports/stock-csv?include_inactive=${includeInactive}`;

    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (includeInactive) params.set("include_inactive", "true");

    const [activeList, filteredList, lowList] = await Promise.all([
      apiRequest("/products"),
      apiRequest(`/products${params.toString() ? `?${params.toString()}` : ""}`),
      apiRequest("/reports/low-stock"),
    ]);

    state.products = filteredList;
    const totalUnits = activeList.reduce((sum, p) => sum + Number(p.current_stock || 0), 0);
    const totalValue = activeList.reduce((sum, p) => sum + Number(p.stock_value || 0), 0);

    $("kpiProducts").textContent = String(activeList.length);
    $("kpiUnits").textContent = String(totalUnits);
    $("kpiValue").textContent = `$${totalValue.toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
    $("kpiLow").textContent = String(lowList.length);

    renderCatalogue(filteredList);
    renderLowStock(lowList);
  }

  function renderCatalogue(products) {
    const body = $("catalogueBody");
    if (!products.length) {
      body.innerHTML = '<tr><td colspan="9" class="empty-cell">No matching products found.</td></tr>';
      return;
    }
    body.innerHTML = products
      .map(
        (p) => `
      <tr>
        <td class="mono">${escapeHtml(p.sku)}</td>
        <td class="wrap-cell">${escapeHtml(p.name)}</td>
        <td>${escapeHtml(p.category)}</td>
        <td class="num">$${Number(p.unit_price).toFixed(2)}</td>
        <td class="num">${p.current_stock}</td>
        <td class="num">${p.reorder_level}</td>
        <td class="num">$${Number(p.stock_value).toFixed(2)}</td>
        <td>${statusBadge(p)}</td>
        <td>
          <div class="row-actions">
            <button class="btn btn-sm" data-action="receive" data-sku="${escapeHtml(p.sku)}">+IN</button>
            <button class="btn btn-sm" data-action="issue" data-sku="${escapeHtml(p.sku)}">-OUT</button>
            <button class="btn btn-sm" data-action="adjust" data-sku="${escapeHtml(p.sku)}">Adjust</button>
            <button class="btn btn-sm" data-action="edit" data-sku="${escapeHtml(p.sku)}">Edit</button>
            <button class="btn btn-sm ${p.is_active ? "btn-danger" : ""}" data-action="toggle" data-sku="${escapeHtml(p.sku)}">
              ${p.is_active ? "Deactivate" : "Reactivate"}
            </button>
          </div>
        </td>
      </tr>`
      )
      .join("");
  }

  function renderLowStock(items) {
    const body = $("lowStockBody");
    if (!items.length) {
      body.innerHTML = '<tr><td colspan="8" class="empty-cell">All active products are above reorder levels.</td></tr>';
      return;
    }
    body.innerHTML = items
      .map(
        (p) => `
      <tr>
        <td class="mono">${escapeHtml(p.sku)}</td>
        <td class="wrap-cell">${escapeHtml(p.name)}</td>
        <td>${escapeHtml(p.category)}</td>
        <td class="num">$${Number(p.unit_price).toFixed(2)}</td>
        <td class="num">${p.current_stock}</td>
        <td class="num">${p.reorder_level}</td>
        <td>${statusBadge(p)}</td>
        <td>
          <button class="btn btn-sm btn-primary" data-action="receive" data-sku="${escapeHtml(p.sku)}">Restock (+IN)</button>
        </td>
      </tr>`
      )
      .join("");
  }

  async function loadMovements() {
    const params = new URLSearchParams();
    const sku = $("movSkuFilter").value.trim();
    const mtype = $("movTypeFilter").value;
    const adjOnly = $("movAdjOnlyChk").checked;
    const limit = $("movLimitInput").value.trim() || "100";

    if (sku) params.set("sku", sku);
    if (mtype) params.set("movement_type", mtype);
    if (adjOnly) params.set("adjustments_only", "true");
    params.set("limit", limit);

    const rows = await apiRequest(`/movements?${params.toString()}`);
    state.movements = rows;
    const body = $("movementsBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="9" class="empty-cell">No stock movements found.</td></tr>';
      return;
    }
    body.innerHTML = rows
      .map((m) => {
        const adjTag = m.is_adjustment
          ? `<span class="badge badge-adj">${
              m.related_movement_id ? `ADJ #${m.related_movement_id}` : "ADJ"
            }</span>`
          : "";
        return `
        <tr>
          <td class="num mono">${m.id}</td>
          <td class="mono">${escapeHtml(m.movement_at.slice(0, 19).replace("T", " "))}</td>
          <td class="mono">${escapeHtml(m.sku)}</td>
          <td class="wrap-cell">${escapeHtml(m.product_name)}</td>
          <td>${movementBadge(m)}</td>
          <td class="num">${m.quantity}</td>
          <td>${escapeHtml(m.performed_by)}</td>
          <td class="wrap-cell">${adjTag}${escapeHtml(m.reference)}</td>
          <td>
            <button class="btn btn-sm" data-action="adjust-ref" data-sku="${escapeHtml(m.sku)}" data-id="${m.id}">Correct / Adjust</button>
          </td>
        </tr>`;
      })
      .join("");
  }

  async function loadDailySummary() {
    const targetDate = $("dailyDateInput").value;
    const url = targetDate
      ? `/reports/daily-summary?date=${encodeURIComponent(targetDate)}`
      : "/reports/daily-summary";
    const summary = await apiRequest(url);
    $("dailySummaryTotals").innerHTML = `
      <span><strong>Date:</strong> ${escapeHtml(summary.summary_date)}</span>
      <span><strong>Transactions:</strong> ${summary.transaction_count}</span>
      <span><strong>Total Received (IN):</strong> +${summary.total_received}</span>
      <span><strong>Total Issued (OUT):</strong> -${summary.total_issued}</span>
      <span><strong>Net Change:</strong> ${summary.net_change >= 0 ? "+" : ""}${summary.net_change}</span>
    `;

    const itemsBody = $("dailyItemsBody");
    if (!summary.items.length) {
      itemsBody.innerHTML = '<tr><td colspan="6" class="empty-cell">No stock movements recorded on this date.</td></tr>';
    } else {
      itemsBody.innerHTML = summary.items
        .map(
          (i) => `
        <tr>
          <td class="mono">${escapeHtml(i.sku)}</td>
          <td class="wrap-cell">${escapeHtml(i.product_name)}</td>
          <td class="num">${i.total_in}</td>
          <td class="num">${i.total_out}</td>
          <td class="num">${i.net_change >= 0 ? "+" : ""}${i.net_change}</td>
          <td class="num">${i.transaction_count}</td>
        </tr>`
        )
        .join("");
    }

    const mvBody = $("dailyMovementsBody");
    if (!summary.movements.length) {
      mvBody.innerHTML = '<tr><td colspan="7" class="empty-cell">No transactions for this date.</td></tr>';
    } else {
      mvBody.innerHTML = summary.movements
        .map(
          (m) => `
        <tr>
          <td class="num mono">${m.id}</td>
          <td class="mono">${escapeHtml(m.movement_at.slice(0, 19).replace("T", " "))}</td>
          <td class="mono">${escapeHtml(m.sku)}</td>
          <td>${movementBadge(m)}</td>
          <td class="num">${m.quantity}</td>
          <td>${escapeHtml(m.performed_by)}</td>
          <td class="wrap-cell">${m.is_adjustment ? '<span class="badge badge-adj">ADJ</span>' : ""}${escapeHtml(m.reference)}</td>
        </tr>`
        )
        .join("");
    }
  }

  async function loadReorderSuggestions() {
    const days = $("reordDaysInput").value.trim() || "28";
    const weeks = $("reordWeeksInput").value.trim() || "2";
    const onlyRec = $("reordOnlyChk").checked;
    const params = new URLSearchParams({
      lookback_days: days,
      target_weeks_cover: weeks,
      only_recommended: String(onlyRec),
    });
    const rows = await apiRequest(`/reports/reorder-suggestions?${params.toString()}`);
    const body = $("reorderBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="10" class="empty-cell">No reorder suggestions found.</td></tr>';
      return;
    }
    body.innerHTML = rows
      .map(
        (s) => `
      <tr>
        <td class="mono">${escapeHtml(s.sku)}</td>
        <td class="wrap-cell">${escapeHtml(s.product_name)}</td>
        <td>${escapeHtml(s.category)}</td>
        <td class="num">${s.current_stock}</td>
        <td class="num">${s.reorder_level}</td>
        <td class="num">${s.total_sold_in_window}</td>
        <td class="num">${Number(s.avg_weekly_sales).toFixed(2)}</td>
        <td class="num">${s.target_stock_level}</td>
        <td class="num"><strong>${s.suggested_order_qty}</strong></td>
        <td class="num">$${Number(s.estimated_order_cost || 0).toFixed(2)}</td>
      </tr>`
      )
      .join("");
  }

  async function refreshAll() {
    await Promise.all([
      loadKpisAndCatalogue(),
      loadMovements(),
      loadDailySummary(),
      loadReorderSuggestions(),
    ]);
  }

  function showAddProductModal() {
    openModal({
      title: "Add Product [Admin]",
      submitLabel: "Add Product",
      fields: [
        { name: "sku", label: "Unique SKU", placeholder: "e.g. ELEC-1011" },
        { name: "name", label: "Product Name" },
        { name: "category", label: "Category", placeholder: "e.g. Audio, Storage" },
        { name: "unit_price", label: "Unit Price", type: "number", step: "0.01" },
        { name: "reorder_level", label: "Reorder Level", type: "number", value: "5" },
        { name: "initial_stock", label: "Opening Stock", type: "number", value: "0" },
      ],
      onSubmit: async (vals) => {
        const created = await apiRequest("/products", {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            name: vals.name,
            category: vals.category,
            unit_price: Number(vals.unit_price),
            reorder_level: Number(vals.reorder_level),
            initial_stock: Number(vals.initial_stock),
          }),
        });
        await refreshAll();
        showToast(`Added product '${created.sku}' (${created.name}).`);
      },
    });
  }

  function showEditProductModal(sku) {
    const product = state.products.find((p) => p.sku === sku);
    if (!product) return;
    openModal({
      title: `Edit Product - ${product.sku}`,
      submitLabel: "Save Changes",
      fields: [
        { name: "new_sku", label: "SKU", value: product.sku },
        { name: "name", label: "Product Name", value: product.name },
        { name: "category", label: "Category", value: product.category },
        {
          name: "unit_price",
          label: "Unit Price",
          type: "number",
          step: "0.01",
          value: Number(product.unit_price).toFixed(2),
        },
        {
          name: "reorder_level",
          label: "Reorder Level",
          type: "number",
          value: String(product.reorder_level),
        },
      ],
      onSubmit: async (vals) => {
        const updated = await apiRequest(`/products/${encodeURIComponent(product.sku)}`, {
          method: "PATCH",
          body: JSON.stringify({
            new_sku: vals.new_sku,
            name: vals.name,
            category: vals.category,
            unit_price: Number(vals.unit_price),
            reorder_level: Number(vals.reorder_level),
          }),
        });
        await refreshAll();
        showToast(`Updated '${updated.sku}'.`);
      },
    });
  }

  function showStockMovementModal(direction, presetSku = "") {
    const isReceive = direction === "IN";
    openModal({
      title: isReceive ? "Receive Stock (+IN)" : "Issue Stock (-OUT)",
      submitLabel: isReceive ? "Record Receipt" : "Record Issue",
      fields: [
        { name: "sku", label: "Product SKU", value: presetSku },
        { name: "quantity", label: "Quantity", type: "number" },
        {
          name: "reference",
          label: isReceive ? "Reference / PO Note" : "Reference / Sale Order",
          placeholder: isReceive ? "e.g. PO-2026-01" : "e.g. INV-3050",
        },
        {
          name: "movement_at",
          label: "Date/Time ISO (leave blank for now)",
          placeholder: "YYYY-MM-DDTHH:MM:SS",
        },
      ],
      onSubmit: async (vals) => {
        const endpoint = isReceive ? "/stock/receive" : "/stock/issue";
        const res = await apiRequest(endpoint, {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            quantity: Number(vals.quantity),
            reference: vals.reference,
            movement_at: vals.movement_at.trim() || null,
          }),
        });
        await refreshAll();
        if (!isReceive && res.is_low_stock) {
          showToast(
            `Issued ${res.movement.quantity} of '${res.movement.sku}'. LOW-STOCK ALERT (${res.current_stock} left)!`,
            "warn"
          );
        } else {
          showToast(
            `Recorded ${res.movement.movement_type} ${res.movement.quantity} for '${res.movement.sku}' (Stock: ${res.current_stock}).`
          );
        }
      },
    });
  }

  function showAdjustModal(presetSku = "", relatedId = "") {
    openModal({
      title: "Traceable Stock Adjustment",
      submitLabel: "Record Adjustment",
      fields: [
        { name: "sku", label: "Product SKU", value: presetSku },
        {
          name: "mode",
          label: "Adjustment Mode",
          type: "select",
          value: "delta",
          options: [
            { value: "delta", label: "Delta (+/- quantity)" },
            { value: "counted", label: "Counted Physical Stock" },
          ],
        },
        { name: "value", label: "Quantity Delta or Counted Stock", type: "number" },
        {
          name: "reason",
          label: "Traceable Reason / Audit Note",
          placeholder: "e.g. Physical stocktake correction",
        },
        { name: "related_movement_id", label: "Related Movement ID (optional)", value: relatedId },
        { name: "movement_at", label: "Date/Time ISO (leave blank for now)" },
      ],
      onSubmit: async (vals) => {
        const isCounted = vals.mode === "counted";
        const relRaw = vals.related_movement_id.trim();
        const res = await apiRequest("/stock/adjust", {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            quantity_delta: isCounted ? null : Number(vals.value),
            counted_quantity: isCounted ? Number(vals.value) : null,
            reason: vals.reason,
            related_movement_id: relRaw ? Number(relRaw) : null,
            movement_at: vals.movement_at.trim() || null,
          }),
        });
        await refreshAll();
        showToast(
          `Recorded adjustment #${res.movement.id} for '${res.movement.sku}' (Stock: ${res.current_stock}).`
        );
      },
    });
  }

  function showCreateUserModal() {
    openModal({
      title: "Create User [Admin]",
      submitLabel: "Create User",
      fields: [
        { name: "username", label: "Username (no spaces)" },
        { name: "full_name", label: "Full Name" },
        {
          name: "role",
          label: "Role",
          type: "select",
          value: "STAFF",
          options: [
            { value: "STAFF", label: "STAFF" },
            { value: "ADMIN", label: "ADMIN" },
          ],
        },
      ],
      onSubmit: async (vals) => {
        const user = await apiRequest("/users", {
          method: "POST",
          body: JSON.stringify(vals),
        });
        await loadUsers();
        showToast(`Created user '${user.username}' (${user.role}).`);
      },
    });
  }

  function activateTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
  }

  function bindEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => activateTab(btn.dataset.tab));
    });

    $("kpiLowCard").addEventListener("click", () => activateTab("lowStock"));
    $("actorSelect").addEventListener("change", (e) => {
      state.actor = e.target.value;
      showToast(`Active user switched to '${state.actor}'.`);
    });

    $("newUserBtn").addEventListener("click", showCreateUserModal);
    $("addProductBtn").addEventListener("click", showAddProductModal);
    $("searchBtn").addEventListener("click", () => loadKpisAndCatalogue().catch((e) => showToast(e.message, "error")));
    $("clearSearchBtn").addEventListener("click", () => {
      $("searchInput").value = "";
      loadKpisAndCatalogue().catch((e) => showToast(e.message, "error"));
    });
    $("includeInactiveChk").addEventListener("change", () =>
      loadKpisAndCatalogue().catch((e) => showToast(e.message, "error"))
    );
    $("searchInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") loadKpisAndCatalogue().catch((err) => showToast(err.message, "error"));
    });

    $("movFilterBtn").addEventListener("click", () => loadMovements().catch((e) => showToast(e.message, "error")));
    $("movAdjOnlyChk").addEventListener("change", () => loadMovements().catch((e) => showToast(e.message, "error")));
    $("refreshLowBtn").addEventListener("click", () => loadKpisAndCatalogue().catch((e) => showToast(e.message, "error")));
    $("loadDailyBtn").addEventListener("click", () => loadDailySummary().catch((e) => showToast(e.message, "error")));
    $("calcReorderBtn").addEventListener("click", () => loadReorderSuggestions().catch((e) => showToast(e.message, "error")));
    $("reordOnlyChk").addEventListener("change", () => loadReorderSuggestions().catch((e) => showToast(e.message, "error")));

    $("catalogueBody").addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-action]");
      if (!btn) return;
      const { action, sku } = btn.dataset;
      if (action === "receive") showStockMovementModal("IN", sku);
      else if (action === "issue") showStockMovementModal("OUT", sku);
      else if (action === "adjust") showAdjustModal(sku);
      else if (action === "edit") showEditProductModal(sku);
      else if (action === "toggle") {
        const product = state.products.find((p) => p.sku === sku);
        if (!product) return;
        const verb = product.is_active ? "deactivate" : "reactivate";
        try {
          await apiRequest(`/products/${encodeURIComponent(sku)}/${verb}`, { method: "POST" });
          await refreshAll();
          showToast(`${product.is_active ? "Deactivated" : "Reactivated"} '${sku}'.`);
        } catch (err) {
          showToast(err.message, "error");
        }
      }
    });

    $("lowStockBody").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action='receive']");
      if (btn) showStockMovementModal("IN", btn.dataset.sku);
    });

    $("movementsBody").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action='adjust-ref']");
      if (btn) showAdjustModal(btn.dataset.sku, btn.dataset.id);
    });

    $("modalCloseBtn").addEventListener("click", closeModal);
    $("modalCancelBtn").addEventListener("click", closeModal);
    $("modalBackdrop").addEventListener("click", (e) => {
      if (e.target === $("modalBackdrop")) closeModal();
    });

    $("modalForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.submitHandler) return;
      const vals = {};
      $("modalFields")
        .querySelectorAll("input, select")
        .forEach((el) => {
          vals[el.name] = el.value;
        });
      const errorBox = $("modalError");
      errorBox.textContent = "";
      errorBox.classList.remove("visible");
      try {
        await state.submitHandler(vals);
        closeModal();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.classList.add("visible");
      }
    });
  }

  async function init() {
    const validTabs = new Set(["catalogue", "movements", "lowStock", "dailySummary", "reorder"]);
    const requestedTab = new URLSearchParams(window.location.search).get("tab");
    if (requestedTab && validTabs.has(requestedTab)) {
      activateTab(requestedTab);
    }

    const today = new Date();
    const yyyy = today.getFullYear();
    const mm = String(today.getMonth() + 1).padStart(2, "0");
    const dd = String(today.getDate()).padStart(2, "0");
    $("dailyDateInput").value = `${yyyy}-${mm}-${dd}`;

    bindEvents();
    try {
      await loadUsers();
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
```

### 5.15 `inventory_system/__init__.py`

Public exports for the `inventory_system` package.

```python
"""Inventory & Stock Control System package."""

from inventory_system.exceptions import (
    DatabaseError,
    DuplicateSKUError,
    InactiveProductError,
    InsufficientStockError,
    InventoryError,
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
from inventory_system.service import InventoryService

__all__ = [
    "DailyMovementSummary",
    "DatabaseError",
    "DuplicateSKUError",
    "InactiveProductError",
    "InsufficientStockError",
    "InventoryError",
    "InventoryService",
    "MovementType",
    "PermissionDeniedError",
    "Product",
    "ProductNotFoundError",
    "ReorderSuggestion",
    "StockMovement",
    "User",
    "UserRole",
    "ValidationError",
]
```

### 5.16 `inventory_system/exceptions.py`

Custom domain exception hierarchy (`InventoryError` subclasses).

```python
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
```

### 5.17 `inventory_system/models.py`

Immutable OOP dataclasses and enums (`Product`, `StockMovement`, `User`, etc.).

```python
"""Domain models and enums for the Inventory & Stock Control System."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class MovementType(str, Enum):
    """Supported stock movement directions."""

    IN = "IN"
    OUT = "OUT"

    @classmethod
    def parse(cls, value: str) -> "MovementType":
        """Parse common movement type strings into a MovementType enum."""
        normalized = (value or "").strip().upper()
        aliases = {
            "IN": cls.IN,
            "RECEIVE": cls.IN,
            "RECEIVED": cls.IN,
            "STOCK_IN": cls.IN,
            "OUT": cls.OUT,
            "ISSUE": cls.OUT,
            "ISSUED": cls.OUT,
            "SALE": cls.OUT,
            "SOLD": cls.OUT,
            "STOCK_OUT": cls.OUT,
        }
        if normalized not in aliases:
            raise ValueError(
                f"Invalid movement type '{value}'. Expected 'IN' (received) or 'OUT' (issued)."
            )
        return aliases[normalized]


class UserRole(str, Enum):
    """Role-based access levels."""

    ADMIN = "ADMIN"
    STAFF = "STAFF"

    @classmethod
    def parse(cls, value: str) -> "UserRole":
        """Parse role string case-insensitively."""
        normalized = (value or "").strip().upper()
        try:
            return cls(normalized)
        except ValueError as exc:
            raise ValueError(
                f"Invalid user role '{value}'. Expected 'ADMIN' or 'STAFF'."
            ) from exc


@dataclass(frozen=True)
class User:
    """System user account with role permissions."""

    id: int
    username: str
    full_name: str
    role: UserRole
    is_active: bool = True
    created_at: str = ""


@dataclass(frozen=True)
class Product:
    """Product catalogue item with computed current stock balance."""

    id: int
    sku: str
    name: str
    category: str
    unit_price: float
    reorder_level: int
    is_active: bool
    current_stock: int = 0
    created_at: str = ""
    updated_at: str = ""

    @property
    def is_low_stock(self) -> bool:
        """Return True when an active product is at or below its reorder level."""
        return self.is_active and self.current_stock <= self.reorder_level

    @property
    def stock_status(self) -> str:
        """Human-readable inventory health status."""
        if not self.is_active:
            return "INACTIVE"
        if self.current_stock == 0:
            return "OUT OF STOCK"
        if self.current_stock <= self.reorder_level:
            return "LOW STOCK"
        return "OK"

    @property
    def stock_value(self) -> float:
        """Total valuation of current stock at unit price."""
        return round(self.unit_price * self.current_stock, 2)


@dataclass(frozen=True)
class StockMovement:
    """Immutable stock movement ledger entry."""

    id: int
    product_id: int
    sku: str
    product_name: str
    movement_type: MovementType
    quantity: int
    movement_at: str
    reference: str
    performed_by: str
    created_at: str = ""
    is_adjustment: bool = False
    related_movement_id: Optional[int] = None


@dataclass(frozen=True)
class DailyProductSummary:
    """Per-product daily aggregate of received and issued quantities."""

    sku: str
    product_name: str
    total_in: int
    total_out: int
    net_change: int
    transaction_count: int


@dataclass(frozen=True)
class DailyMovementSummary:
    """Daily stock movement totals and item breakdown."""

    summary_date: str
    total_received: int
    total_issued: int
    net_change: int
    transaction_count: int
    items: tuple[DailyProductSummary, ...]
    movements: tuple[StockMovement, ...]


@dataclass(frozen=True)
class ReorderSuggestion:
    """Data-driven reorder recommendation based on average weekly sales."""

    sku: str
    product_name: str
    category: str
    current_stock: int
    reorder_level: int
    total_sold_in_window: int
    lookback_days: int
    avg_weekly_sales: float
    target_stock_level: int
    suggested_order_qty: int
    estimated_order_cost: Optional[float]
```

### 5.18 `inventory_system/validators.py`

Centralized validation for SKUs, text, prices, integers, and ISO timestamps.

```python
"""Input validation and normalization helpers."""

from __future__ import annotations

from datetime import datetime
import math
from typing import Optional

from inventory_system.exceptions import ValidationError


def validate_non_blank(value: object, field_name: str, max_length: int = 200) -> str:
    """Ensure a string field is present, non-blank, and within length bounds."""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a text value.")
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{field_name} cannot be blank.")
    if len(cleaned) > max_length:
        raise ValidationError(f"{field_name} cannot exceed {max_length} characters.")
    return cleaned


def validate_sku(sku: object) -> str:
    """Validate product SKU (non-blank, no internal whitespace)."""
    cleaned = validate_non_blank(sku, "SKU", max_length=64)
    if any(ch.isspace() for ch in cleaned):
        raise ValidationError("SKU cannot contain spaces.")
    return cleaned


def validate_positive_price(value: object) -> float:
    """Validate unit price as a finite, strictly positive currency value."""
    if isinstance(value, bool):
        raise ValidationError("Unit price must be a positive number.")
    try:
        numeric = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValidationError("Unit price must be a valid number.") from exc

    if not math.isfinite(numeric) or numeric <= 0:
        raise ValidationError("Unit price must be greater than 0.")

    rounded = round(numeric, 2)
    if rounded <= 0:
        raise ValidationError("Unit price must be at least 0.01.")
    return rounded


_SQLITE_INT_MAX = 9_223_372_036_854_775_807
_SQLITE_INT_MIN = -9_223_372_036_854_775_808


def _parse_whole_number(value: object, field_name: str) -> int:
    """Parse an integer value while rejecting booleans, decimals, and overflows."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a whole number.")
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ValidationError(f"{field_name} must be a whole number.")
        parsed = int(value)
    elif isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValidationError(f"{field_name} cannot be blank.")
        if "_" in stripped:
            raise ValidationError(f"{field_name} must be a valid whole number.")
        try:
            parsed = int(stripped)
        except ValueError as exc:
            raise ValidationError(f"{field_name} must be a valid whole number.") from exc
    else:
        raise ValidationError(f"{field_name} must be a whole number.")

    if parsed < _SQLITE_INT_MIN or parsed > _SQLITE_INT_MAX:
        raise ValidationError(f"{field_name} is outside the supported integer range.")
    return parsed


def validate_positive_quantity(value: object, field_name: str = "Quantity") -> int:
    """Validate stock movement quantity as a strictly positive integer."""
    parsed = _parse_whole_number(value, field_name)
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return parsed


def validate_non_negative_int(value: object, field_name: str) -> int:
    """Validate an integer field that must be zero or positive."""
    parsed = _parse_whole_number(value, field_name)
    if parsed < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return parsed


def validate_non_zero_int(value: object, field_name: str) -> int:
    """Validate an integer adjustment delta that cannot be zero."""
    parsed = _parse_whole_number(value, field_name)
    if parsed == 0:
        raise ValidationError(f"{field_name} cannot be 0.")
    return parsed


def validate_reorder_level(value: object) -> int:
    """Validate reorder threshold as a non-negative integer."""
    return validate_non_negative_int(value, "Reorder level")


def validate_date_str(date_value: object) -> str:
    """Validate YYYY-MM-DD calendar date string."""
    cleaned = validate_non_blank(date_value, "Date", max_length=20)
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(
            f"Invalid date '{cleaned}'. Expected format YYYY-MM-DD."
        ) from exc
    return parsed.strftime("%Y-%m-%d")


def normalize_timestamp(value: Optional[datetime | str] = None) -> str:
    """Normalize optional timestamp to ISO-8601 YYYY-MM-DDTHH:MM:SS string."""
    if value is None:
        return datetime.now().replace(microsecond=0).isoformat()
    if isinstance(value, datetime):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValidationError("Timestamp cannot be blank.")
        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise ValidationError(
                f"Invalid timestamp '{cleaned}'. Use ISO format YYYY-MM-DDTHH:MM:SS."
            ) from exc
        return parsed.replace(microsecond=0).isoformat()
    raise ValidationError("Timestamp must be a datetime or ISO-8601 string.")
```

### 5.19 `inventory_system/database.py`

SQLite connection manager, auto-setup, idempotent migrations, and `BEGIN IMMEDIATE` transactions.

```python
"""SQLite database management and transaction-safe connection handling."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator, Optional

from inventory_system.exceptions import DatabaseError

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


class DatabaseManager:
    """Manages SQLite connections, automatic schema setup, and atomic transactions."""

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        schema_path: str | Path = DEFAULT_SCHEMA_PATH,
        timeout: float = 10.0,
    ) -> None:
        self._is_memory = str(db_path) == ":memory:"
        self.db_path = ":memory:" if self._is_memory else str(Path(db_path))
        self.schema_path = Path(schema_path)
        self.timeout = timeout
        self._memory_conn: Optional[sqlite3.Connection] = None

    def _create_connection(self) -> sqlite3.Connection:
        if not self._is_memory:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(
            self.db_path,
            timeout=self.timeout,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(f"PRAGMA busy_timeout = {int(self.timeout * 1000)};")
        return conn

    def _get_connection(self) -> tuple[sqlite3.Connection, bool]:
        if self._is_memory:
            if self._memory_conn is None:
                self._memory_conn = self._create_connection()
            return self._memory_conn, False
        return self._create_connection(), True

    @staticmethod
    def _migrate_stock_movements(conn: sqlite3.Connection) -> None:
        """Add traceability columns idempotently to pre-existing stock_movements tables."""
        columns = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(stock_movements);").fetchall()
        }
        statements: list[str] = []
        if "is_adjustment" not in columns:
            statements.append(
                "ALTER TABLE stock_movements ADD COLUMN is_adjustment INTEGER NOT NULL DEFAULT 0 CHECK (is_adjustment IN (0, 1));"
            )
        if "related_movement_id" not in columns:
            statements.append(
                "ALTER TABLE stock_movements ADD COLUMN related_movement_id INTEGER REFERENCES stock_movements(id) ON DELETE RESTRICT;"
            )
        if not statements:
            return
        conn.execute("BEGIN IMMEDIATE;")
        try:
            for stmt in statements:
                conn.execute(stmt)
            conn.execute("COMMIT;")
        except sqlite3.Error:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise

    def initialize(self, seed_default_users: bool = True) -> None:
        """Create database tables, triggers, views, and optional default users."""
        if not self.schema_path.exists():
            raise DatabaseError(f"Database schema file not found: {self.schema_path}")

        schema_sql = self.schema_path.read_text(encoding="utf-8")
        conn, should_close = self._get_connection()
        try:
            existing_tables = {
                str(row["name"])
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table';"
                ).fetchall()
            }
            if "stock_movements" in existing_tables:
                self._migrate_stock_movements(conn)
            conn.executescript(schema_sql)
            conn.execute("PRAGMA foreign_keys = ON;")
            if seed_default_users:
                conn.execute("BEGIN IMMEDIATE;")
                try:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO users (username, full_name, role, is_active)
                        VALUES ('admin', 'Store Owner (Admin)', 'ADMIN', 1)
                        """
                    )
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO users (username, full_name, role, is_active)
                        VALUES ('staff', 'Sales Associate (Staff)', 'STAFF', 1)
                        """
                    )
                    conn.execute("COMMIT;")
                except sqlite3.Error:
                    conn.execute("ROLLBACK;")
                    raise
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize database: {exc}") from exc
        finally:
            if should_close:
                conn.close()

    @contextmanager
    def read_connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured connection for read queries."""
        conn, should_close = self._get_connection()
        try:
            yield conn
        except sqlite3.Error as exc:
            raise DatabaseError(f"Database read error: {exc}") from exc
        finally:
            if should_close:
                conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection inside an immediate atomic SQLite transaction."""
        conn, should_close = self._get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn
            conn.execute("COMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            if should_close:
                conn.close()

    def close(self) -> None:
        """Close persistent connection if using an in-memory database."""
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None
```

### 5.20 `inventory_system/repository.py`

Parameterized SQL queries for users, products, movements, and summaries.

```python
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
```

### 5.21 `inventory_system/service.py`

Business rules, RBAC enforcement, stock adjustments, reorder suggestions, and CSV export.

```python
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
```

### 5.22 `inventory_system/cli.py`

Menu-driven console UI and non-interactive CLI subcommand handlers.

```python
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
```

### 5.23 `inventory_system/gui.py`

Tkinter desktop GUI (`InventoryDesktopApp`) across 5 operational tabs.

```python
"""Tkinter desktop GUI for the Inventory & Stock Control System."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional, Sequence

from inventory_system.database import DEFAULT_DB_PATH
from inventory_system.exceptions import InventoryError
from inventory_system.models import Product, StockMovement
from inventory_system.service import InventoryService


@dataclass(frozen=True)
class FormField:
    """Declarative field specification for modal input dialogs."""

    key: str
    label: str
    default: str = ""
    options: Optional[tuple[str, ...]] = None


class _FormDialog(tk.Toplevel):
    """Reusable modal form dialog with inline validation error feedback."""

    def __init__(
        self,
        parent: tk.Misc,
        title: str,
        fields: Sequence[FormField],
        on_submit: Callable[[dict[str, str]], None],
        submit_label: str = "Save",
    ) -> None:
        super().__init__(parent)
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.resizable(False, False)
        self._on_submit = on_submit
        self._vars: dict[str, tk.StringVar] = {}

        container = ttk.Frame(self, padding=16)
        container.grid(row=0, column=0, sticky="nsew")

        first_widget: Optional[tk.Widget] = None
        for idx, field in enumerate(fields):
            ttk.Label(container, text=field.label).grid(
                row=idx, column=0, sticky="w", padx=(0, 12), pady=5
            )
            var = tk.StringVar(value=field.default)
            self._vars[field.key] = var
            if field.options:
                widget: tk.Widget = ttk.Combobox(
                    container,
                    textvariable=var,
                    values=field.options,
                    state="readonly",
                    width=34,
                )
            else:
                widget = ttk.Entry(container, textvariable=var, width=37)
            widget.grid(row=idx, column=1, sticky="ew", pady=5)
            if first_widget is None:
                first_widget = widget

        self._error_var = tk.StringVar(value="")
        error_lbl = ttk.Label(
            container,
            textvariable=self._error_var,
            foreground="#b91c1c",
            wraplength=360,
        )
        error_lbl.grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(6, 4))

        btn_row = ttk.Frame(container)
        btn_row.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(8, 0))
        ttk.Button(btn_row, text="Cancel", command=self.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(btn_row, text=submit_label, command=self._handle_submit).pack(side="right")

        self.bind("<Return>", lambda _e: self._handle_submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        if first_widget is not None:
            first_widget.focus_set()

        self.update_idletasks()
        self._center_over_parent(parent)

    def _center_over_parent(self, parent: tk.Misc) -> None:
        top = parent.winfo_toplevel()
        px = top.winfo_rootx() + max(0, (top.winfo_width() - self.winfo_width()) // 2)
        py = top.winfo_rooty() + max(0, (top.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{px}+{py}")

    def _handle_submit(self) -> None:
        values = {key: var.get() for key, var in self._vars.items()}
        try:
            self._on_submit(values)
        except (InventoryError, ValueError) as exc:
            self._error_var.set(str(exc))
            return
        self.destroy()


def _create_treeview(
    parent: tk.Misc, columns: Sequence[tuple[str, str, int, str]]
) -> ttk.Treeview:
    """Create a Treeview with vertical/horizontal scrollbars inside a frame."""
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)

    col_ids = [col[0] for col in columns]
    tree = ttk.Treeview(frame, columns=col_ids, show="headings", selectmode="browse")
    for col_id, heading, width, anchor in columns:
        tree.heading(col_id, text=heading)
        tree.column(col_id, width=width, minwidth=min(width, 60), anchor=anchor)  # type: ignore[arg-type]

    y_scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    x_scroll = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

    tree.grid(row=0, column=0, sticky="nsew")
    y_scroll.grid(row=0, column=1, sticky="ns")
    x_scroll.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return tree


def _set_tree_rows(
    tree: ttk.Treeview, rows: Sequence[tuple[tuple[object, ...], tuple[str, ...]]]
) -> None:
    """Replace all items in a Treeview cleanly."""
    for item_id in tree.get_children():
        tree.delete(item_id)
    for values, tags in rows:
        tree.insert("", "end", values=values, tags=tags)


class InventoryDesktopApp:
    """Desktop GUI managing product catalogue, stock ledger, and inventory reports."""

    def __init__(
        self,
        root: tk.Tk,
        db_path: str | Path = DEFAULT_DB_PATH,
        default_actor: str = "admin",
    ) -> None:
        self.root = root
        self.service = InventoryService(db_path=db_path, default_actor=default_actor)
        self.root.title("Inventory & Stock Control System")
        self.root.geometry("1180x720")
        self.root.minsize(980, 620)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._configure_styles()
        self._build_layout()
        self.refresh_all()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Header.TLabel", font=("Segoe UI", 15, "bold"))
        style.configure("Subtle.TLabel", foreground="#475569", font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel", foreground="#475569", font=("Segoe UI", 9))
        style.configure("CardValue.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("AlertValue.TLabel", foreground="#b45309", font=("Segoe UI", 14, "bold"))
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill="both", expand=True)

        self._build_header(outer)
        self._build_kpi_bar(outer)

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True, pady=(8, 4))

        self._build_catalogue_tab()
        self._build_movements_tab()
        self._build_low_stock_tab()
        self._build_daily_summary_tab()
        self._build_reorder_tab()

        self._status_var = tk.StringVar(value=f"Database: {self.service.db.db_path}")
        ttk.Label(outer, textvariable=self._status_var, style="Subtle.TLabel").pack(
            anchor="w", pady=(4, 0)
        )

    def _build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent)
        header.pack(fill="x", pady=(0, 8))

        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        ttk.Label(
            title_col,
            text="Inventory & Stock Control System",
            style="Header.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            title_col,
            text="Product catalogue, immutable stock ledger, low-stock alerts, and CSV reporting",
            style="Subtle.TLabel",
        ).pack(anchor="w")

        user_col = ttk.Frame(header)
        user_col.pack(side="right")
        ttk.Label(user_col, text="Active User:").pack(side="left", padx=(0, 6))
        self._user_var = tk.StringVar()
        self._user_combo = ttk.Combobox(
            user_col, textvariable=self._user_var, state="readonly", width=22
        )
        self._user_combo.pack(side="left", padx=(0, 6))
        self._user_combo.bind("<<ComboboxSelected>>", self._on_user_selected)
        ttk.Button(user_col, text="New User [Admin]", command=self._open_create_user_dialog).pack(
            side="left"
        )

    def _build_kpi_bar(self, parent: ttk.Frame) -> None:
        kpi_frame = ttk.Frame(parent)
        kpi_frame.pack(fill="x", pady=(0, 6))

        self._kpi_products_var = tk.StringVar(value="0")
        self._kpi_units_var = tk.StringVar(value="0")
        self._kpi_value_var = tk.StringVar(value="0.00")
        self._kpi_low_var = tk.StringVar(value="0")

        cards = [
            ("Active Products", self._kpi_products_var, "CardValue.TLabel"),
            ("Total Units in Stock", self._kpi_units_var, "CardValue.TLabel"),
            ("Inventory Valuation", self._kpi_value_var, "CardValue.TLabel"),
            ("Low-Stock Alerts", self._kpi_low_var, "AlertValue.TLabel"),
        ]
        for idx, (label, var, value_style) in enumerate(cards):
            card = ttk.LabelFrame(kpi_frame, text=label, padding=(12, 6))
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 6, 0))
            ttk.Label(card, textvariable=var, style=value_style).pack(anchor="w")
            kpi_frame.columnconfigure(idx, weight=1)

    # ---- Tab 1: Product Catalogue ----

    def _build_catalogue_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Product Catalogue")

        search_bar = ttk.Frame(tab)
        search_bar.pack(fill="x", pady=(0, 8))
        ttk.Label(search_bar, text="Search (SKU / Name / Category):").pack(side="left")
        self._search_var = tk.StringVar()
        search_entry = ttk.Entry(search_bar, textvariable=self._search_var, width=32)
        search_entry.pack(side="left", padx=(6, 6))
        search_entry.bind("<Return>", lambda _e: self.refresh_catalogue())

        self._include_inactive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            search_bar,
            text="Include Deactivated",
            variable=self._include_inactive_var,
            command=self.refresh_catalogue,
        ).pack(side="left", padx=(4, 8))
        ttk.Button(search_bar, text="Search", command=self.refresh_catalogue).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(search_bar, text="Clear", command=self._clear_search).pack(side="left")

        action_bar = ttk.Frame(tab)
        action_bar.pack(fill="x", pady=(0, 8))
        actions = [
            ("Add Product [Admin]", self._open_add_product_dialog),
            ("Edit Selected [Admin]", self._open_edit_product_dialog),
            ("Deactivate / Reactivate [Admin]", self._toggle_selected_product_active),
            ("Receive Stock (+IN)", self._open_receive_dialog),
            ("Issue Stock (-OUT)", self._open_issue_dialog),
            ("Adjust Stock", self._open_adjust_from_catalogue),
            ("Export CSV", self._export_csv_dialog),
        ]
        for text, cmd in actions:
            ttk.Button(action_bar, text=text, command=cmd).pack(side="left", padx=(0, 6))

        cols = (
            ("sku", "SKU", 110, "w"),
            ("name", "Product Name", 240, "w"),
            ("category", "Category", 130, "w"),
            ("unit_price", "Unit Price", 90, "e"),
            ("current_stock", "Stock", 75, "e"),
            ("reorder_level", "Reorder", 75, "e"),
            ("stock_value", "Stock Value", 105, "e"),
            ("status", "Status", 120, "center"),
            ("active", "Active", 65, "center"),
        )
        self.catalogue_tree = _create_treeview(tab, cols)
        self._apply_status_tags(self.catalogue_tree)

    # ---- Tab 2: Stock Movements ----

    def _build_movements_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Stock Movements")

        filter_bar = ttk.Frame(tab)
        filter_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_bar, text="SKU:").pack(side="left")
        self._mov_sku_var = tk.StringVar()
        ttk.Entry(filter_bar, textvariable=self._mov_sku_var, width=16).pack(
            side="left", padx=(4, 10)
        )

        ttk.Label(filter_bar, text="Type:").pack(side="left")
        self._mov_type_var = tk.StringVar(value="ALL")
        ttk.Combobox(
            filter_bar,
            textvariable=self._mov_type_var,
            values=("ALL", "IN", "OUT"),
            state="readonly",
            width=8,
        ).pack(side="left", padx=(4, 10))

        self._mov_adj_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            filter_bar,
            text="Adjustments Only",
            variable=self._mov_adj_only_var,
            command=self.refresh_movements,
        ).pack(side="left", padx=(0, 10))

        ttk.Label(filter_bar, text="Limit:").pack(side="left")
        self._mov_limit_var = tk.StringVar(value="100")
        ttk.Entry(filter_bar, textvariable=self._mov_limit_var, width=7).pack(
            side="left", padx=(4, 10)
        )

        ttk.Button(filter_bar, text="Apply Filter", command=self.refresh_movements).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(
            filter_bar,
            text="Correct / Adjust Selected Movement",
            command=self._open_adjust_from_movement,
        ).pack(side="right")

        cols = (
            ("id", "ID", 55, "e"),
            ("movement_at", "Date / Time", 155, "w"),
            ("sku", "SKU", 105, "w"),
            ("product_name", "Product", 200, "w"),
            ("movement_type", "Type", 60, "center"),
            ("quantity", "Qty", 65, "e"),
            ("performed_by", "By", 85, "w"),
            ("is_adjustment", "Adj?", 55, "center"),
            ("related_id", "Ref #", 60, "e"),
            ("reference", "Reference / Reason", 250, "w"),
        )
        self.movements_tree = _create_treeview(tab, cols)

    # ---- Tab 3: Low-Stock Report ----

    def _build_low_stock_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Low-Stock Report")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(
            bar,
            text="Active products whose current stock is at or below their reorder level.",
            style="Subtle.TLabel",
        ).pack(side="left")
        ttk.Button(bar, text="Refresh", command=self.refresh_low_stock).pack(
            side="right", padx=(6, 0)
        )
        ttk.Button(
            bar, text="Receive Restock for Selected", command=self._receive_selected_low_stock
        ).pack(side="right")

        cols = (
            ("sku", "SKU", 110, "w"),
            ("name", "Product Name", 260, "w"),
            ("category", "Category", 140, "w"),
            ("unit_price", "Unit Price", 95, "e"),
            ("current_stock", "Current Stock", 105, "e"),
            ("reorder_level", "Reorder Level", 105, "e"),
            ("status", "Status", 130, "center"),
        )
        self.low_stock_tree = _create_treeview(tab, cols)
        self._apply_status_tags(self.low_stock_tree)

    # ---- Tab 4: Daily Movement Summary ----

    def _build_daily_summary_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Daily Summary")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Date (YYYY-MM-DD):").pack(side="left")
        self._daily_date_var = tk.StringVar(value=date.today().isoformat())
        date_entry = ttk.Entry(bar, textvariable=self._daily_date_var, width=14)
        date_entry.pack(side="left", padx=(6, 8))
        date_entry.bind("<Return>", lambda _e: self.refresh_daily_summary())
        ttk.Button(bar, text="Load Summary", command=self.refresh_daily_summary).pack(side="left")

        self._daily_totals_var = tk.StringVar(value="")
        ttk.Label(bar, textvariable=self._daily_totals_var, font=("Segoe UI", 9, "bold")).pack(
            side="right"
        )

        paned = ttk.PanedWindow(tab, orient="vertical")
        paned.pack(fill="both", expand=True)

        top_frame = ttk.LabelFrame(paned, text="Per-Product Daily Totals", padding=6)
        bottom_frame = ttk.LabelFrame(paned, text="Movements on Selected Date", padding=6)
        paned.add(top_frame, weight=1)
        paned.add(bottom_frame, weight=1)

        item_cols = (
            ("sku", "SKU", 120, "w"),
            ("product_name", "Product Name", 260, "w"),
            ("total_in", "Received (IN)", 110, "e"),
            ("total_out", "Issued (OUT)", 110, "e"),
            ("net_change", "Net Change", 110, "e"),
            ("tx_count", "Transactions", 110, "e"),
        )
        self.daily_items_tree = _create_treeview(top_frame, item_cols)

        mov_cols = (
            ("id", "ID", 55, "e"),
            ("movement_at", "Date / Time", 155, "w"),
            ("sku", "SKU", 110, "w"),
            ("movement_type", "Type", 65, "center"),
            ("quantity", "Qty", 65, "e"),
            ("performed_by", "By", 90, "w"),
            ("reference", "Reference / Reason", 320, "w"),
        )
        self.daily_movements_tree = _create_treeview(bottom_frame, mov_cols)

    # ---- Tab 5: Reorder Suggestions ----

    def _build_reorder_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Reorder Suggestions")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Lookback Days:").pack(side="left")
        self._reord_days_var = tk.StringVar(value="28")
        ttk.Entry(bar, textvariable=self._reord_days_var, width=7).pack(side="left", padx=(4, 12))

        ttk.Label(bar, text="Target Weeks Cover:").pack(side="left")
        self._reord_weeks_var = tk.StringVar(value="2.0")
        ttk.Entry(bar, textvariable=self._reord_weeks_var, width=7).pack(side="left", padx=(4, 12))

        self._reord_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            bar,
            text="Only Recommended (Order > 0)",
            variable=self._reord_only_var,
            command=self.refresh_reorder_suggestions,
        ).pack(side="left", padx=(0, 12))

        ttk.Button(bar, text="Calculate", command=self.refresh_reorder_suggestions).pack(
            side="left"
        )

        cols = (
            ("sku", "SKU", 105, "w"),
            ("product_name", "Product Name", 220, "w"),
            ("category", "Category", 125, "w"),
            ("current_stock", "Stock", 70, "e"),
            ("reorder_level", "Reorder", 75, "e"),
            ("sold_window", "Sold (Window)", 100, "e"),
            ("avg_weekly", "Avg / Wk", 80, "e"),
            ("target_level", "Target", 75, "e"),
            ("order_qty", "Order Qty", 85, "e"),
            ("est_cost", "Est. Cost", 95, "e"),
        )
        self.reorder_tree = _create_treeview(tab, cols)

    @staticmethod
    def _apply_status_tags(tree: ttk.Treeview) -> None:
        tree.tag_configure("LOW STOCK", background="#fef3c7", foreground="#92400e")
        tree.tag_configure("OUT OF STOCK", background="#fee2e2", foreground="#991b1b")
        tree.tag_configure("INACTIVE", foreground="#64748b")

    # ---- Refresh & Data Binding ----

    def refresh_all(self) -> None:
        """Reload users, KPI metrics, and all report tabs from SQLite."""
        self.refresh_users()
        self.refresh_kpis()
        self.refresh_catalogue()
        self.refresh_movements()
        self.refresh_low_stock()
        self.refresh_daily_summary(silent=True)
        self.refresh_reorder_suggestions(silent=True)

    def refresh_users(self) -> None:
        users = self.service.list_users()
        display_items = [f"{u.username} ({u.role.value})" for u in users if u.is_active]
        self._user_combo.configure(values=display_items)
        active = self.service.get_active_user()
        self._user_var.set(f"{active.username} ({active.role.value})")

    def refresh_kpis(self) -> None:
        active_products = self.service.list_products(include_inactive=False)
        low_stock = self.service.get_low_stock_report()
        total_units = sum(p.current_stock for p in active_products)
        total_value = sum(p.stock_value for p in active_products)
        self._kpi_products_var.set(str(len(active_products)))
        self._kpi_units_var.set(str(total_units))
        self._kpi_value_var.set(f"${total_value:,.2f}")
        self._kpi_low_var.set(str(len(low_stock)))

    def refresh_catalogue(self) -> None:
        query = self._search_var.get().strip()
        include_inactive = self._include_inactive_var.get()
        products = (
            self.service.search_products(query, include_inactive=include_inactive)
            if query
            else self.service.list_products(include_inactive=include_inactive)
        )
        rows = [
            (
                (
                    p.sku,
                    p.name,
                    p.category,
                    f"{p.unit_price:.2f}",
                    p.current_stock,
                    p.reorder_level,
                    f"{p.stock_value:.2f}",
                    p.stock_status,
                    "Yes" if p.is_active else "No",
                ),
                (p.stock_status,),
            )
            for p in products
        ]
        _set_tree_rows(self.catalogue_tree, rows)

    def refresh_movements(self) -> None:
        sku_raw = self._mov_sku_var.get().strip()
        mtype_raw = self._mov_type_var.get().strip()
        limit_raw = self._mov_limit_var.get().strip() or "100"
        try:
            movements = self.service.list_movements(
                sku=sku_raw or None,
                movement_type=None if mtype_raw == "ALL" else mtype_raw,
                limit=limit_raw,  # type: ignore[arg-type]
                adjustments_only=self._mov_adj_only_var.get(),
            )
        except InventoryError as exc:
            messagebox.showerror("Movement Filter Error", str(exc))
            return

        rows = [
            (
                (
                    m.id,
                    m.movement_at[:19],
                    m.sku,
                    m.product_name,
                    m.movement_type.value,
                    m.quantity,
                    m.performed_by,
                    "Yes" if m.is_adjustment else "",
                    m.related_movement_id if m.related_movement_id is not None else "",
                    m.reference,
                ),
                (),
            )
            for m in movements
        ]
        _set_tree_rows(self.movements_tree, rows)

    def refresh_low_stock(self) -> None:
        items = self.service.get_low_stock_report()
        rows = [
            (
                (
                    p.sku,
                    p.name,
                    p.category,
                    f"{p.unit_price:.2f}",
                    p.current_stock,
                    p.reorder_level,
                    p.stock_status,
                ),
                (p.stock_status,),
            )
            for p in items
        ]
        _set_tree_rows(self.low_stock_tree, rows)

    def refresh_daily_summary(self, silent: bool = False) -> None:
        date_raw = self._daily_date_var.get().strip() or None
        try:
            summary = self.service.get_daily_movement_summary(date_raw)
        except InventoryError as exc:
            if not silent:
                messagebox.showerror("Invalid Date", str(exc))
            return

        self._daily_totals_var.set(
            f"Date: {summary.summary_date} | Txns: {summary.transaction_count} | "
            f"IN: +{summary.total_received} | OUT: -{summary.total_issued} | "
            f"Net: {summary.net_change:+d}"
        )
        item_rows = [
            (
                (
                    item.sku,
                    item.product_name,
                    item.total_in,
                    item.total_out,
                    f"{item.net_change:+d}",
                    item.transaction_count,
                ),
                (),
            )
            for item in summary.items
        ]
        _set_tree_rows(self.daily_items_tree, item_rows)

        mv_rows = [
            (
                (
                    m.id,
                    m.movement_at[:19],
                    m.sku,
                    m.movement_type.value,
                    m.quantity,
                    m.performed_by,
                    f"[ADJ] {m.reference}" if m.is_adjustment else m.reference,
                ),
                (),
            )
            for m in summary.movements
        ]
        _set_tree_rows(self.daily_movements_tree, mv_rows)

    def refresh_reorder_suggestions(self, silent: bool = False) -> None:
        try:
            days = int(self._reord_days_var.get().strip() or "28")
            weeks = float(self._reord_weeks_var.get().strip() or "2.0")
            suggestions = self.service.get_reorder_suggestions(
                lookback_days=days,
                target_weeks_cover=weeks,
                only_recommended=self._reord_only_var.get(),
            )
        except (InventoryError, ValueError) as exc:
            if not silent:
                messagebox.showerror("Invalid Parameters", str(exc))
            return

        rows = [
            (
                (
                    s.sku,
                    s.product_name,
                    s.category,
                    s.current_stock,
                    s.reorder_level,
                    s.total_sold_in_window,
                    f"{s.avg_weekly_sales:.2f}",
                    s.target_stock_level,
                    s.suggested_order_qty,
                    f"{(s.estimated_order_cost or 0.0):.2f}",
                ),
                (),
            )
            for s in suggestions
        ]
        _set_tree_rows(self.reorder_tree, rows)

    # ---- User Actions & Dialogs ----

    def _clear_search(self) -> None:
        self._search_var.set("")
        self.refresh_catalogue()

    def _on_user_selected(self, _event: object) -> None:
        raw = self._user_var.get()
        username = raw.split(" (", 1)[0].strip()
        if not username:
            return
        try:
            user = self.service.switch_user(username)
            self._status_var.set(f"Switched active user to '{user.username}' ({user.role.value}).")
        except InventoryError as exc:
            messagebox.showerror("User Switch Error", str(exc))
            self.refresh_users()

    def _selected_row_values(self, tree: ttk.Treeview) -> Optional[tuple[object, ...]]:
        selection = tree.selection()
        if not selection:
            return None
        return tuple(tree.item(selection[0], "values"))

    def _get_selected_product(self, tree: Optional[ttk.Treeview] = None) -> Optional[Product]:
        target_tree = tree or self.catalogue_tree
        values = self._selected_row_values(target_tree)
        if not values:
            messagebox.showinfo("Select Product", "Please select a product row first.")
            return None
        try:
            return self.service.get_product(str(values[0]))
        except InventoryError as exc:
            messagebox.showerror("Product Error", str(exc))
            return None

    def _open_create_user_dialog(self) -> None:
        fields = [
            FormField("username", "Username (no spaces)"),
            FormField("full_name", "Full Name"),
            FormField("role", "Role", default="STAFF", options=("STAFF", "ADMIN")),
        ]

        def submit(vals: dict[str, str]) -> None:
            user = self.service.create_user(vals["username"], vals["full_name"], vals["role"])
            self.refresh_users()
            self._status_var.set(f"Created user '{user.username}' ({user.role.value}).")

        _FormDialog(self.root, "Create User [Admin]", fields, submit, submit_label="Create")

    def _open_add_product_dialog(self) -> None:
        fields = [
            FormField("sku", "Unique SKU"),
            FormField("name", "Product Name"),
            FormField("category", "Category"),
            FormField("unit_price", "Unit Price"),
            FormField("reorder_level", "Reorder Level", default="5"),
            FormField("initial_stock", "Opening Stock", default="0"),
        ]

        def submit(vals: dict[str, str]) -> None:
            product = self.service.add_product(
                sku=vals["sku"],
                name=vals["name"],
                category=vals["category"],
                unit_price=vals["unit_price"],  # type: ignore[arg-type]
                reorder_level=vals["reorder_level"],  # type: ignore[arg-type]
                initial_stock=vals["initial_stock"],  # type: ignore[arg-type]
            )
            self.refresh_all()
            self._status_var.set(f"Added product '{product.sku}' ({product.name}).")

        _FormDialog(self.root, "Add Product", fields, submit, submit_label="Add Product")

    def _open_edit_product_dialog(self) -> None:
        product = self._get_selected_product()
        if product is None:
            return

        fields = [
            FormField("new_sku", "SKU", default=product.sku),
            FormField("name", "Product Name", default=product.name),
            FormField("category", "Category", default=product.category),
            FormField("unit_price", "Unit Price", default=f"{product.unit_price:.2f}"),
            FormField("reorder_level", "Reorder Level", default=str(product.reorder_level)),
        ]

        def submit(vals: dict[str, str]) -> None:
            updated = self.service.update_product(
                sku=product.sku,
                new_sku=vals["new_sku"],
                name=vals["name"],
                category=vals["category"],
                unit_price=vals["unit_price"],  # type: ignore[arg-type]
                reorder_level=vals["reorder_level"],  # type: ignore[arg-type]
            )
            self.refresh_all()
            self._status_var.set(f"Updated product '{updated.sku}'.")

        _FormDialog(
            self.root, f"Edit Product - {product.sku}", fields, submit, submit_label="Save Changes"
        )

    def _toggle_selected_product_active(self) -> None:
        product = self._get_selected_product()
        if product is None:
            return
        action_word = "Deactivate" if product.is_active else "Reactivate"
        if not messagebox.askyesno(
            f"{action_word} Product",
            f"{action_word} '{product.sku}' ({product.name})?",
        ):
            return
        try:
            if product.is_active:
                updated = self.service.deactivate_product(product.sku)
                self._status_var.set(f"Deactivated '{updated.sku}'.")
            else:
                updated = self.service.reactivate_product(product.sku)
                self._status_var.set(f"Reactivated '{updated.sku}'.")
            self.refresh_all()
        except InventoryError as exc:
            messagebox.showerror("Permission / Catalog Error", str(exc))

    def _open_receive_dialog(self, preset_sku: Optional[str] = None) -> None:
        if preset_sku is None:
            selected = self._selected_row_values(self.catalogue_tree)
            preset_sku = str(selected[0]) if selected else ""
        fields = [
            FormField("sku", "Product SKU", default=preset_sku),
            FormField("quantity", "Quantity Received"),
            FormField("reference", "Reference / Supplier Note"),
            FormField("movement_at", "Date/Time ISO (blank = now)", default=""),
        ]

        def submit(vals: dict[str, str]) -> None:
            mv = self.service.receive_stock(
                sku=vals["sku"],
                quantity=vals["quantity"],  # type: ignore[arg-type]
                reference=vals["reference"],
                movement_at=vals["movement_at"].strip() or None,
            )
            self.refresh_all()
            self._status_var.set(f"Recorded IN +{mv.quantity} for '{mv.sku}'.")

        _FormDialog(self.root, "Receive Stock (IN)", fields, submit, submit_label="Record Receipt")

    def _receive_selected_low_stock(self) -> None:
        product = self._get_selected_product(self.low_stock_tree)
        if product is not None:
            self._open_receive_dialog(preset_sku=product.sku)

    def _open_issue_dialog(self) -> None:
        selected = self._selected_row_values(self.catalogue_tree)
        preset_sku = str(selected[0]) if selected else ""
        fields = [
            FormField("sku", "Product SKU", default=preset_sku),
            FormField("quantity", "Quantity Issued"),
            FormField("reference", "Reference / Reason"),
            FormField("movement_at", "Date/Time ISO (blank = now)", default=""),
        ]

        def submit(vals: dict[str, str]) -> None:
            mv = self.service.issue_stock(
                sku=vals["sku"],
                quantity=vals["quantity"],  # type: ignore[arg-type]
                reference=vals["reference"],
                movement_at=vals["movement_at"].strip() or None,
            )
            updated = self.service.get_product(mv.sku)
            self.refresh_all()
            self._status_var.set(
                f"Recorded OUT -{mv.quantity} for '{mv.sku}' (Stock: {updated.current_stock})."
            )
            if updated.is_low_stock:
                messagebox.showwarning(
                    "Low-Stock Alert",
                    f"'{updated.sku}' ({updated.name}) is now at {updated.current_stock} unit(s) "
                    f"(reorder level: {updated.reorder_level}).",
                )

        _FormDialog(self.root, "Issue Stock (OUT)", fields, submit, submit_label="Record Issue")

    def _open_adjust_from_catalogue(self) -> None:
        selected = self._selected_row_values(self.catalogue_tree)
        preset_sku = str(selected[0]) if selected else ""
        self._open_adjust_dialog(preset_sku=preset_sku)

    def _open_adjust_from_movement(self) -> None:
        selected = self._selected_row_values(self.movements_tree)
        if not selected:
            messagebox.showinfo(
                "Select Movement", "Please select a historical movement row to reference."
            )
            return
        self._open_adjust_dialog(
            preset_sku=str(selected[2]),
            related_id=str(selected[0]),
        )

    def _open_adjust_dialog(self, preset_sku: str = "", related_id: str = "") -> None:
        fields = [
            FormField("sku", "Product SKU", default=preset_sku),
            FormField(
                "mode",
                "Adjustment Mode",
                default="Delta (+/- quantity)",
                options=("Delta (+/- quantity)", "Counted Physical Stock"),
            ),
            FormField("value", "Quantity Delta or Physical Count"),
            FormField("reason", "Traceable Adjustment Reason"),
            FormField("related_id", "Related Movement ID (optional)", default=related_id),
            FormField("movement_at", "Date/Time ISO (blank = now)", default=""),
        ]

        def submit(vals: dict[str, str]) -> None:
            is_counted = vals["mode"] == "Counted Physical Stock"
            rel_raw = vals["related_id"].strip()
            mv = self.service.adjust_stock(
                sku=vals["sku"],
                quantity_delta=None if is_counted else vals["value"],  # type: ignore[arg-type]
                counted_quantity=vals["value"] if is_counted else None,  # type: ignore[arg-type]
                reason=vals["reason"],
                related_movement_id=rel_raw or None,  # type: ignore[arg-type]
                movement_at=vals["movement_at"].strip() or None,
            )
            updated = self.service.get_product(mv.sku)
            self.refresh_all()
            sign = "+" if mv.movement_type.value == "IN" else "-"
            self._status_var.set(
                f"Recorded adjustment #{mv.id} ({sign}{mv.quantity}) for '{mv.sku}' "
                f"(Stock: {updated.current_stock})."
            )

        _FormDialog(
            self.root, "Traceable Stock Adjustment", fields, submit, submit_label="Record Adjustment"
        )

    def _export_csv_dialog(self) -> None:
        default_dir = Path(__file__).resolve().parent.parent / "reports"
        default_dir.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export Stock Report CSV",
            initialdir=str(default_dir),
            initialfile="stock_report.csv",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not chosen:
            return
        try:
            saved = self.service.export_stock_report_csv(
                chosen, include_inactive=self._include_inactive_var.get()
            )
            self._status_var.set(f"Exported CSV report to {saved}")
            messagebox.showinfo("Export Complete", f"Stock report exported to:\n{saved}")
        except (InventoryError, OSError) as exc:
            messagebox.showerror("Export Failed", str(exc))

    def on_close(self) -> None:
        """Close SQLite connections cleanly and exit."""
        try:
            self.service.close()
        finally:
            self.root.destroy()


def run_gui(
    db_path: str | Path = DEFAULT_DB_PATH,
    default_actor: str = "admin",
) -> int:
    """Launch the Tkinter desktop application."""
    root = tk.Tk()
    InventoryDesktopApp(root=root, db_path=db_path, default_actor=default_actor)
    root.mainloop()
    return 0
```

### 5.24 `tests/__init__.py`

Test package initializer.

```python
"""Test suite package for Inventory & Stock Control System."""
```

### 5.25 `tests/test_inventory.py`

Acceptance, validation, persistence, concurrency, migration, CLI, and RBAC unit tests.

```python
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
```

### 5.26 `tests/test_api.py`

End-to-end FastAPI & web UI endpoint tests via `TestClient`.

```python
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
```

### 5.27 `tests/test_gui.py`

Tkinter desktop GUI state, dialog validation, and persistence tests.

```python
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
```
