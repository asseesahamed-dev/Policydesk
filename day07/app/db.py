"""SQLite connection, transaction boundaries, and idempotent SQL migrations."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


class Database:
    """Manage SQLite sessions and schema migrations for a single database file."""

    def __init__(self, path: str) -> None:
        self.path = Path(path)
        if path != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 10000")
        return conn

    @contextmanager
    def session(self, write: bool = False) -> Iterator[sqlite3.Connection]:
        """Commit if the block succeeds; roll back if an exception escapes."""
        conn = self._connect()
        try:
            # IMMEDIATE acquires the write lock up front so concurrent writers do not deadlock.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def migrate(self) -> list[str]:
        """Apply any pending SQL files in MIGRATIONS once each, returning applied names."""
        ran: list[str] = []
        with self.session(write=True) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)")
            applied = {row["name"] for row in conn.execute("SELECT name FROM schema_version")}
            for sql_file in sorted(MIGRATIONS.glob("*.sql")):
                if sql_file.name in applied:
                    continue
                _run_statements(conn, sql_file.read_text(encoding="utf-8"))
                conn.execute(
                    "INSERT INTO schema_version (name) VALUES (?)",
                    (sql_file.name,),
                )
                ran.append(sql_file.name)
        return ran


def _run_statements(conn: sqlite3.Connection, script: str) -> None:
    """Execute each SQL statement inside the caller's open transaction."""
    buffer = ""
    for line in script.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            buffer = ""
            if statement:
                conn.execute(statement)
    if buffer.strip():
        conn.execute(buffer.strip())
