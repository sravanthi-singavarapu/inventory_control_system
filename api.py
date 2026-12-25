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
