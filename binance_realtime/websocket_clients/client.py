"""
Base WebSocket client for Binance data streams.
"""
import json
import threading
import time
import websocket
from websocket import WebSocketApp
from typing import Optional
from utils.logger import get_logger


class WebSocketClient:
    """Base WebSocket client for Binance streams."""
    
    def __init__(self, url: str, name: str):
        self.url = url
        self.name = name
        self.logger = get_logger(f"WebSocket.{name}")
        self.ws: Optional[websocket.WebSocket] = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self.reconnect_delay = 5  # seconds
    
    def on_message(self, ws, message):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(message)
            self.process_message(data)
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON message: {e}")
        except Exception as e:
            self.logger.error(f"Error processing message: {e}")
    
    def on_error(self, ws, error):
        """Handle WebSocket errors."""
        self.logger.error(f"WebSocket error: {error}")
    
    def on_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket connection close."""
        self.logger.warning(f"WebSocket connection closed: {close_status_code} - {close_msg}")
        self.running = False
    
    def on_open(self, ws):
        """Handle WebSocket connection open."""
        self.logger.info(f"WebSocket connection opened for {self.name}")
        self.reconnect_attempts = 0
    
    def process_message(self, data: dict):
        """Process incoming message data. Must be overridden by subclasses."""
        raise NotImplementedError("Subclasses must implement process_message")
    
    def start(self):
        """Start the WebSocket connection in a separate thread."""
        if self.running:
            self.logger.warning(f"WebSocket {self.name} is already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run, name=f"{self.name}Thread")
        self.thread.daemon = True
        self.thread.start()
        self.logger.info(f"Started WebSocket {self.name} thread")
    
    def stop(self):
        """Stop the WebSocket connection."""
        self.running = False
        if self.ws:
            self.ws.close()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        self.logger.info(f"Stopped WebSocket {self.name}")
    
    def _run(self):
        """Main WebSocket loop with reconnection logic."""
        while self.running:
            try:
                self.logger.info(f"Connecting to {self.url}")
                self.ws = WebSocketApp(
                    self.url,
                    on_message=self.on_message,
                    on_error=self.on_error,
                    on_close=self.on_close,
                    on_open=self.on_open
                )
                
                self.ws.run_forever(
                    ping_interval=20,
                    ping_timeout=10
                )
                
            except Exception as e:
                self.logger.error(f"WebSocket error in {self.name}: {e}")
            
            if self.running:
                self.reconnect_attempts += 1
                if self.reconnect_attempts <= self.max_reconnect_attempts:
                    self.logger.info(f"Attempting to reconnect in {self.reconnect_delay} seconds... "
                                   f"(Attempt {self.reconnect_attempts}/{self.max_reconnect_attempts})")
                    time.sleep(self.reconnect_delay)
                else:
                    self.logger.error(f"Max reconnection attempts reached for {self.name}")
                    self.running = False
    
    def is_connected(self) -> bool:
        """Check if WebSocket is connected."""
        return self.ws is not None and self.running
