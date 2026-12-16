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
