"""
Thread-safe SQLite connection management.
"""
import sqlite3
import threading
from typing import Optional
from config.settings import Settings


class DatabaseConnection:
    """Thread-safe database connection manager."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._local = threading.local()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a thread-local database connection."""
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            self._local.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0
            )
            # Enable WAL mode for better concurrent access
            self._local.connection.execute("PRAGMA journal_mode=WAL")
            # Set synchronous mode for better performance
            self._local.connection.execute("PRAGMA synchronous=NORMAL")
            # Set cache size for better performance
            self._local.connection.execute("PRAGMA cache_size=10000")
        
        return self._local.connection
    
    def execute_query(self, query: str, params: tuple = ()) -> list:
        """Execute a single query and return results."""
        connection = self.get_connection()
        cursor = connection.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()
    
    def execute_many(self, query: str, data: list) -> None:
        """Execute a batch insert/update operation."""
        connection = self.get_connection()
        cursor = connection.cursor()
        cursor.executemany(query, data)
        connection.commit()
    
    def close_connection(self) -> None:
        """Close the thread-local connection."""
        if hasattr(self._local, 'connection') and self._local.connection is not None:
            self._local.connection.close()
            self._local.connection = None


# Global database connection instance
db_connection = DatabaseConnection(Settings.DB_PATH)


