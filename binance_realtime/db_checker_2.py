"""
Quick SQLite database checker for the binance_realtime project.

Usage examples (run from the binance_realtime directory):
  python db_checker_2.py
  python db_checker_2.py --db data/binance_data.db --limit 5 --table-limit 5
"""

import argparse
import os
import sqlite3
import sys


def connect_database(db_path: str) -> sqlite3.Connection:
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at: {db_path}")
    return sqlite3.connect(db_path)


def get_count(cursor: sqlite3.Cursor, table: str) -> int:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    return int(cursor.fetchone()[0])


def fetch_recent(cursor: sqlite3.Cursor, table: str, limit: int) -> list:
    # Prefer an indexable chronological column if available
    order_col = "timestamp" if table in {"trades", "order_book"} else "id"
    cursor.execute(f"SELECT * FROM {table} ORDER BY {order_col} DESC LIMIT ?", (limit,))
    return cursor.fetchall()


def main() -> None:
    parser = argparse.ArgumentParser(description="Check SQLite DB contents for binance_realtime")
    parser.add_argument(
        "--db", dest="db_path", default="data/binance_data.db", help="Path to SQLite DB"
    )
    parser.add_argument(
        "--limit", dest="limit", type=int, default=10, help="Rows to show per table"
    )
    parser.add_argument(
        "--table-limit", dest="table_limit", type=int, default=10, help="Alias for --limit"
    )
    args = parser.parse_args()

    limit = args.table_limit if args.table_limit else args.limit
    db_path = args.db_path

    try:
        conn = connect_database(db_path)
    except Exception as exc:
        print(f"Error opening DB: {exc}")
        sys.exit(1)

    with conn:
        cur = conn.cursor()

        # Show counts
        try:
            trades_count = get_count(cur, "trades")
        except Exception as exc:
            print(f"trades: error -> {exc}")
            trades_count = 0

        try:
            order_book_count = get_count(cur, "order_book")
        except Exception as exc:
            print(f"order_book: error -> {exc}")
            order_book_count = 0

        print(f"DB: {db_path}")
        print(f"trades rows: {trades_count}")
        print(f"order_book rows: {order_book_count}")

        # Show samples
        if trades_count:
            print("\nRecent trades:")
            try:
                rows = fetch_recent(cur, "trades", limit)
                for r in rows:
                    # (id, timestamp, event_time, symbol, trade_id, price, quantity, buyer_is_maker, first_trade_id, last_trade_id)
                    print(r)
            except Exception as exc:
                print(f"Error reading trades: {exc}")

        if order_book_count:
            print("\nRecent order_book updates:")
            try:
                rows = fetch_recent(cur, "order_book", limit)
                for r in rows:
                    # (id, timestamp, event_time, symbol, side, price, quantity, update_id)
                    print(r)
            except Exception as exc:
                print(f"Error reading order_book: {exc}")


if __name__ == "__main__":
    main()
