"""
Configuration settings for Binance real-time data collection.
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Configuration settings for the Binance data collection system."""
    
    # Database settings
    DB_PATH = os.getenv('DB_PATH', 'data/binance_data.db')
    
    # Trading symbol
    SYMBOL = os.getenv('SYMBOL', 'btcusdt').lower()
    
    # Logging settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = 'logs/app.log'
    
    # WebSocket settings
    WEBSOCKET_BASE_URL = 'wss://fstream.binance.com/ws'
    DEPTH_UPDATE_INTERVAL = '100ms'
    
    # Performance settings
    BATCH_SIZE = 100
    BUFFER_FLUSH_INTERVAL = 5  # seconds
    
    # WebSocket connection settings
    CONNECTION_TIMEOUT = 10
    PING_INTERVAL = 20
    PING_TIMEOUT = 10
    
    @classmethod
    def get_depth_url(cls) -> str:
        """Get the WebSocket URL for order book depth updates."""
        return f"{cls.WEBSOCKET_BASE_URL}/{cls.SYMBOL}@depth@{cls.DEPTH_UPDATE_INTERVAL}"
    
    @classmethod
    def get_trades_url(cls) -> str:
        """Get the WebSocket URL for aggregate trades."""
        return f"{cls.WEBSOCKET_BASE_URL}/{cls.SYMBOL}@aggTrade"
    
    @classmethod
    def ensure_directories(cls):
        """Ensure required directories exist."""
        os.makedirs(os.path.dirname(cls.DB_PATH), exist_ok=True)
        os.makedirs(os.path.dirname(cls.LOG_FILE), exist_ok=True)


