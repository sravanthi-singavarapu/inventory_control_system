"""Main entry point for the Inventory & Stock Control System."""

import sys

from inventory_system.cli import run_cli


if __name__ == "__main__":
    sys.exit(run_cli())
