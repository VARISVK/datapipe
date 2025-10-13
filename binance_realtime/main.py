"""
Main entry point for Binance real-time data collection.
"""
import sys
import os
import time
import signal
import threading
from typing import Optional

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import Settings
from database.connection import db_connection
from database.models import DatabaseInitializer
from websocket_clients.orderbook_stream import OrderBookStream
from websocket_clients.trades_stream import TradesStream
from utils.logger import setup_logging, get_logger


class BinanceDataCollector:
    """Main application class for Binance data collection."""
    
    def __init__(self):
        self.logger = get_logger("BinanceCollector")
        self.order_book_stream: Optional[OrderBookStream] = None
        self.trades_stream: Optional[TradesStream] = None
        self.running = False
        self.stats_thread: Optional[threading.Thread] = None
    
    def initialize_database(self):
        """Initialize database tables."""
        try:
            connection = db_connection.get_connection()
            DatabaseInitializer.initialize_database(connection)
            self.logger.info("Database initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
    
    def start_streams(self):
        """Start both WebSocket streams."""
        try:
            # Create order book stream
            depth_url = Settings.get_depth_url()
            self.order_book_stream = OrderBookStream(depth_url)
            self.order_book_stream.start()
            
            # Create trades stream
            trades_url = Settings.get_trades_url()
            self.trades_stream = TradesStream(trades_url)
            self.trades_stream.start()
            
            self.logger.info(f"Started data collection for {Settings.SYMBOL.upper()}")
            self.logger.info(f"Order book stream: {depth_url}")
            self.logger.info(f"Trades stream: {trades_url}")
            
        except Exception as e:
            self.logger.error(f"Failed to start streams: {e}")
            raise
    
    def start_stats_monitor(self):
        """Start statistics monitoring thread."""
        def stats_loop():
            while self.running:
                try:
                    time.sleep(30)  # Print stats every 30 seconds
                    if self.running:
                        self.print_stats()
                except Exception as e:
                    self.logger.error(f"Error in stats monitor: {e}")
        
        self.stats_thread = threading.Thread(target=stats_loop, name="StatsThread")
        self.stats_thread.daemon = True
        self.stats_thread.start()
    
    def print_stats(self):
        """Print current statistics."""
        try:
            if self.order_book_stream:
                order_book_stats = self.order_book_stream.get_stats()
                self.logger.info(f"Order book buffer size: {order_book_stats.get('buffer_size', 0)}")
            
            if self.trades_stream:
                trades_stats = self.trades_stream.get_stats()
                self.logger.info(f"Trades processed: {trades_stats.get('trades_processed', 0)}")
            
            # Database stats
            db_stats = db_connection.execute_query("SELECT COUNT(*) FROM order_book")[0][0]
            trades_count = db_connection.execute_query("SELECT COUNT(*) FROM trades")[0][0]
            self.logger.info(f"Database records - Order book: {db_stats}, Trades: {trades_count}")
            
        except Exception as e:
            self.logger.error(f"Error getting stats: {e}")
    
    def stop_streams(self):
        """Stop both WebSocket streams."""
        self.logger.info("Stopping data collection...")
        
        if self.order_book_stream:
            self.order_book_stream.stop()
            self.logger.info("Order book stream stopped")
        
        if self.trades_stream:
            self.trades_stream.stop()
            self.logger.info("Trades stream stopped")
    
    def run(self):
        """Main application loop."""
        try:
            # Ensure directories exist
            Settings.ensure_directories()
            
            # Setup logging
            setup_logging()
            
            self.logger.info("Starting Binance real-time data collection...")
            self.logger.info(f"Symbol: {Settings.SYMBOL.upper()}")
            self.logger.info(f"Database: {Settings.DB_PATH}")
            self.logger.info(f"Log file: {Settings.LOG_FILE}")
            
            # Initialize database
            self.initialize_database()
            
            # Start streams
            self.start_streams()
            
            # Start stats monitoring
            self.running = True
            self.start_stats_monitor()
            
            self.logger.info("Data collection started successfully!")
            self.logger.info("Press Ctrl+C to stop...")
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal...")
        except Exception as e:
            self.logger.error(f"Application error: {e}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup resources."""
        self.running = False
        
        # Stop streams
        self.stop_streams()
        
        # Close database connections
        try:
            db_connection.close_connection()
            self.logger.info("Database connections closed")
        except Exception as e:
            self.logger.error(f"Error closing database connections: {e}")
        
        self.logger.info("Application shutdown complete")


def signal_handler(signum, frame):
    """Handle shutdown signals."""
    print("\nReceived shutdown signal...")
    sys.exit(0)


def main():
    """Main entry point."""
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and run application
    app = BinanceDataCollector()
    app.run()


if __name__ == "__main__":
    main()
