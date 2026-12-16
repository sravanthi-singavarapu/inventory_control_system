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
