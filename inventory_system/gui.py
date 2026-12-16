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
