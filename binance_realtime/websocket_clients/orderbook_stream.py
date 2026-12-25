"""
Order book depth stream with buffered batch inserts.
"""

import time

from config.settings import Settings
from database.operations import DatabaseOperations
from utils.helpers import format_number, get_timestamp
from websocket_clients.client import WebSocketClient


class OrderBookStream(WebSocketClient):
    """WebSocket client for order book depth updates with buffering."""

    def __init__(self, url: str):
        super().__init__(url, "OrderBook")
        self.db_operations = DatabaseOperations()
        self.last_flush_time = time.time()

    def process_message(self, data: dict):
        """Process order book depth update message."""
        try:
            # Validate message structure
            if data.get("e") != "depthUpdate":
                return

            symbol = data.get("s", "").upper()
            event_time = data.get("E", 0)
            update_id = data.get("u", 0)

            if not symbol or not event_time or not update_id:
                return

            current_timestamp = get_timestamp()

            # Process bids
            bids = data.get("b", [])
            bid_count = 0
            for bid in bids:
                if len(bid) >= 2:
                    price = format_number(bid[0])
                    quantity = format_number(bid[1])

                    if price > 0 and quantity >= 0:
                        self.db_operations.add_to_order_book_buffer(
                            (
                                current_timestamp,
                                event_time,
                                symbol,
                                "bid",
                                price,
                                quantity,
                                update_id,
                            )
                        )
                        bid_count += 1

            # Process asks
            asks = data.get("a", [])
            ask_count = 0
            for ask in asks:
                if len(ask) >= 2:
                    price = format_number(ask[0])
                    quantity = format_number(ask[1])

                    if price > 0 and quantity >= 0:
                        self.db_operations.add_to_order_book_buffer(
                            (
                                current_timestamp,
                                event_time,
                                symbol,
                                "ask",
                                price,
                                quantity,
                                update_id,
                            )
                        )
                        ask_count += 1

            # Show real-time order book updates
            if bid_count > 0 or ask_count > 0:
                self.logger.info(
                    f"Order Book Update: {bid_count} bids, {ask_count} asks updated (ID: {update_id})"
                )

                # Show top 3 bids and asks
                if bids:
                    top_bids = sorted(bids, key=lambda x: float(x[0]), reverse=True)[:3]
                    bid_str = " | ".join([f"${float(b[0]):,.2f} ({b[1]})" for b in top_bids])
                    self.logger.info(f"Top Bids: {bid_str}")

                if asks:
                    top_asks = sorted(asks, key=lambda x: float(x[0]))[:3]
                    ask_str = " | ".join([f"${float(a[0]):,.2f} ({a[1]})" for a in top_asks])
                    self.logger.info(f"Top Asks: {ask_str}")

            # Check if buffer should be flushed
            if self.db_operations.should_flush_buffer(
                Settings.BATCH_SIZE, Settings.BUFFER_FLUSH_INTERVAL
            ):
                self.flush_buffer()

        except Exception as e:
            self.logger.error(f"Error processing order book message: {e}")

    def stop(self):
        """Stop the stream and write any rows still buffered."""
        super().stop()
        # The buffer belongs to the stream thread, so only touch it once that thread has exited.
        if not (self.thread and self.thread.is_alive()):
            self.flush_buffer()

    def flush_buffer(self):
        """Flush the order book buffer to database."""
        try:
            self.db_operations.flush_order_book_buffer()
            self.logger.debug("Flushed order book buffer to database")
        except Exception as e:
            self.logger.error(f"Error flushing order book buffer: {e}")

    def get_stats(self) -> dict:
        """Get current statistics."""
        return self.db_operations.get_connection_stats()
