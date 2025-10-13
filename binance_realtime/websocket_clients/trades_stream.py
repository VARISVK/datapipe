"""
Aggregate trades stream for real-time trade data.
"""
from websocket_clients.client import WebSocketClient
from database.operations import DatabaseOperations
from utils.helpers import format_number, get_timestamp, format_trade_side
from utils.logger import get_logger


class TradesStream(WebSocketClient):
    """WebSocket client for aggregate trades stream."""
    
    def __init__(self, url: str):
        super().__init__(url, "Trades")
        self.db_operations = DatabaseOperations()
        self.trade_count = 0
    
    def process_message(self, data: dict):
        """Process aggregate trade message."""
        try:
            # Validate message structure
            if data.get('e') != 'aggTrade':
                return
            
            symbol = data.get('s', '').upper()
            event_time = data.get('E', 0)
            trade_id = data.get('a', 0)
            price = format_number(data.get('p', 0))
            quantity = format_number(data.get('q', 0))
            buyer_is_maker = data.get('m', False)
            first_trade_id = data.get('f', 0)
            last_trade_id = data.get('l', 0)
            
            if not symbol or not event_time or not trade_id or price <= 0 or quantity <= 0:
                return
            
            current_timestamp = get_timestamp()
            
            # Insert trade immediately
            trade_data = (
                current_timestamp,
                event_time,
                symbol,
                trade_id,
                price,
                quantity,
                buyer_is_maker,
                first_trade_id,
                last_trade_id
            )
            
            self.db_operations.insert_trade(trade_data)
            
            # Log trade information
            self.trade_count += 1
            side = format_trade_side(buyer_is_maker)
            
            self.logger.info(
                f"Trade #{self.trade_count}: {symbol} {side} {quantity} @ {price} "
                f"(ID: {trade_id})"
            )
            
        except Exception as e:
            self.logger.error(f"Error processing trade message: {e}")
    
    def get_stats(self) -> dict:
        """Get current statistics."""
        stats = self.db_operations.get_connection_stats()
        stats['trades_processed'] = self.trade_count
        return stats
