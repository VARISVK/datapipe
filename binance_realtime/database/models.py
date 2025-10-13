"""
Database models and table schemas for Binance data collection.
"""
import sqlite3
from typing import Optional


class OrderBookModel:
    """Model for order book depth data."""
    
    @staticmethod
    def create_table(connection: sqlite3.Connection) -> None:
        """Create the order_book table with proper indexes."""
        cursor = connection.cursor()
        
        # Create order_book table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_book (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                event_time INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                update_id INTEGER NOT NULL
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_book_timestamp 
            ON order_book(timestamp)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_book_symbol_side 
            ON order_book(symbol, side)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_order_book_price 
            ON order_book(price)
        """)
        
        connection.commit()
    
    @staticmethod
    def insert_batch(connection: sqlite3.Connection, data: list) -> None:
        """Insert a batch of order book data."""
        cursor = connection.cursor()
        cursor.executemany("""
            INSERT INTO order_book 
            (timestamp, event_time, symbol, side, price, quantity, update_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, data)
        connection.commit()


class TradeModel:
    """Model for trade data."""
    
    @staticmethod
    def create_table(connection: sqlite3.Connection) -> None:
        """Create the trades table with proper indexes."""
        cursor = connection.cursor()
        
        # Create trades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                event_time INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                trade_id INTEGER UNIQUE NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                buyer_is_maker BOOLEAN NOT NULL,
                first_trade_id INTEGER NOT NULL,
                last_trade_id INTEGER NOT NULL
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_timestamp 
            ON trades(timestamp)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_symbol 
            ON trades(symbol)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_trade_id 
            ON trades(trade_id)
        """)
        
        connection.commit()
    
    @staticmethod
    def insert_trade(connection: sqlite3.Connection, data: tuple) -> None:
        """Insert a single trade record."""
        cursor = connection.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO trades 
            (timestamp, event_time, symbol, trade_id, price, quantity, 
             buyer_is_maker, first_trade_id, last_trade_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, data)
        connection.commit()


class DatabaseInitializer:
    """Initialize database tables."""
    
    @staticmethod
    def initialize_database(connection: sqlite3.Connection) -> None:
        """Initialize all database tables."""
        OrderBookModel.create_table(connection)
        TradeModel.create_table(connection)


