"""
Database operations for Binance data collection.
"""
import time
from typing import List, Tuple, Optional
from database.connection import db_connection
from database.models import OrderBookModel, TradeModel


class DatabaseOperations:
    """Database operations for storing Binance data."""
    
    def __init__(self):
        self.order_book_buffer = []
        self.last_flush_time = time.time()
    
    def insert_order_book_batch(self, data: List[Tuple]) -> None:
        """Insert a batch of order book data."""
        if not data:
            return
        
        try:
            OrderBookModel.insert_batch(db_connection.get_connection(), data)
        except Exception as e:
            # Log error but don't crash
            print(f"Error inserting order book batch: {e}")
    
    def add_to_order_book_buffer(self, data: Tuple) -> None:
        """Add order book data to buffer."""
        self.order_book_buffer.append(data)
    
    def flush_order_book_buffer(self) -> None:
        """Flush order book buffer to database."""
        if self.order_book_buffer:
            self.insert_order_book_batch(self.order_book_buffer)
            self.order_book_buffer.clear()
            self.last_flush_time = time.time()
    
    def should_flush_buffer(self, batch_size: int, flush_interval: float) -> bool:
        """Check if buffer should be flushed."""
        current_time = time.time()
        return (len(self.order_book_buffer) >= batch_size or 
                (current_time - self.last_flush_time) >= flush_interval)
    
    def insert_trade(self, data: Tuple) -> None:
        """Insert a single trade record."""
        try:
            TradeModel.insert_trade(db_connection.get_connection(), data)
        except Exception as e:
            # Log error but don't crash
            print(f"Error inserting trade: {e}")
    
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
                'order_book_records': order_book_count,
                'trades_records': trades_count,
                'buffer_size': len(self.order_book_buffer)
            }
        except Exception as e:
            return {'error': str(e)}


