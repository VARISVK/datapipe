"""
Clear all data from the project's SQLite database.

Usage (from the binance_realtime directory):
  python clear_db.py                 # prompts for confirmation
  python clear_db.py --force         # no prompt, deletes immediately
  python clear_db.py --vacuum        # also runs VACUUM after delete
  python clear_db.py --db path/to.db # custom DB path
"""

import argparse
import os
import sqlite3
import sys


def resolve_default_db_path() -> str:
    """Resolve DB path from project Settings, fallback to default."""
    try:
        # Add project root to path to import settings consistently
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from config.settings import Settings  # type: ignore

        return Settings.DB_PATH
    except Exception:
        return "data/binance_data.db"


def confirm(prompt: str) -> bool:
    try:
        ans = input(prompt + " [y/N]: ").strip().lower()
        return ans in {"y", "yes"}
    except EOFError:
        return False


def table_exists(cur: sqlite3.Cursor, name: str) -> bool:
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (name,))
    return cur.fetchone() is not None


def count_rows(cur: sqlite3.Cursor, table: str) -> int:
    if not table_exists(cur, table):
        return 0
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    row = cur.fetchone()
    return int(row[0]) if row else 0


def clear_tables(conn: sqlite3.Connection, vacuum: bool) -> None:
    cur = conn.cursor()
    # Best-effort deletes; skip if tables are missing
    for table in ("trades", "order_book"):
        if table_exists(cur, table):
            cur.execute(f"DELETE FROM {table}")
    # Reset autoincrement sequences if present
    if table_exists(cur, "sqlite_sequence"):
        cur.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades','order_book')")
    conn.commit()
    if vacuum:
        cur.execute("VACUUM")
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clear all data from the project's SQLite database"
    )
    parser.add_argument(
        "--db", dest="db_path", default=resolve_default_db_path(), help="Path to SQLite DB"
    )
    parser.add_argument("--force", action="store_true", help="Do not prompt for confirmation")
    parser.add_argument(
        "--vacuum", action="store_true", help="Run VACUUM after deletion to reclaim space"
    )
    args = parser.parse_args()

    db_path = args.db_path
    if not os.path.isabs(db_path):
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), db_path)

    if not os.path.exists(db_path):
        print(f"Database file not found: {db_path}")
        sys.exit(1)

    if not args.force:
        if not confirm(f"This will permanently delete ALL data in {db_path}. Continue?"):
            print("Cancelled.")
            return

    try:
        conn = sqlite3.connect(db_path)
    except Exception as exc:
        print(f"Failed to open DB: {exc}")
        sys.exit(1)

    with conn:
        cur = conn.cursor()
        before_trades = count_rows(cur, "trades")
        before_ob = count_rows(cur, "order_book")
        clear_tables(conn, args.vacuum)
        after_trades = count_rows(cur, "trades")
        after_ob = count_rows(cur, "order_book")

    print(f"Cleared database: {db_path}")
    print(f"trades: {before_trades} -> {after_trades}")
    print(f"order_book: {before_ob} -> {after_ob}")
    if args.vacuum:
        print("VACUUM executed.")


if __name__ == "__main__":
    main()
