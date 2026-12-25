"""
Database operations for Binance data collection.
"""

import logging
import time

from database.connection import db_connection
from database.models import OrderBookModel, TradeModel

logger = logging.getLogger(__name__)

# Rows kept for retry while the database cannot be written; the oldest are dropped beyond this.
MAX_BUFFERED_ROWS = 50_000


class DatabaseOperations:
    """Database operations for storing Binance data."""

    def __init__(self):
        self.order_book_buffer = []
        self.last_flush_time = time.time()

    def insert_order_book_batch(self, data: list[tuple]) -> bool:
        """Insert a batch of order book data. Returns False if the write failed."""
        if not data:
            return True

        try:
            OrderBookModel.insert_batch(db_connection.get_connection(), data)
        except Exception:
            logger.exception("Error inserting order book batch")
            return False
        return True

    def add_to_order_book_buffer(self, data: tuple) -> None:
        """Add order book data to buffer."""
        self.order_book_buffer.append(data)

    def flush_order_book_buffer(self) -> None:
        """Flush order book buffer to database."""
        if self.order_book_buffer:
            if self.insert_order_book_batch(self.order_book_buffer):
                self.order_book_buffer.clear()
            else:
                del self.order_book_buffer[:-MAX_BUFFERED_ROWS]
            self.last_flush_time = time.time()

    def should_flush_buffer(self, batch_size: int, flush_interval: float) -> bool:
        """Check if buffer should be flushed."""
        current_time = time.time()
        return (
            len(self.order_book_buffer) >= batch_size
            or (current_time - self.last_flush_time) >= flush_interval
        )

    def insert_trade(self, data: tuple) -> None:
        """Insert a single trade record."""
        try:
            TradeModel.insert_trade(db_connection.get_connection(), data)
        except Exception:
            logger.exception("Error inserting trade")

    def get_connection_stats(self) -> dict:
        """Get database connection statistics."""
        try:
            connection = db_connection.get_connection()
            cursor = connection.cursor()

            # Get table row counts
            cursor.execute("SELECT COUNT(*) FROM order_book")
            order_book_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM trades")
            trades_count = cursor.fetchone()[0]

            return {
                "order_book_records": order_book_count,
                "trades_records": trades_count,
                "buffer_size": len(self.order_book_buffer),
            }
        except Exception as e:
            return {"error": str(e)}
