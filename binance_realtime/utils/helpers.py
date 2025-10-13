"""
Utility functions for data processing and formatting.
"""
import time
from typing import Union


def format_number(value: Union[str, float, int]) -> float:
    """Convert string number to float, handling potential conversion errors."""
    try:
        if isinstance(value, str):
            return float(value)
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def get_timestamp() -> float:
    """Get current Unix timestamp."""
    return time.time()


def format_trade_side(buyer_is_maker: bool) -> str:
    """Format trade side based on buyer_is_maker flag."""
    return "SELL" if buyer_is_maker else "BUY"


def validate_symbol(symbol: str) -> str:
    """Validate and format trading symbol."""
    return symbol.upper().strip()


def format_price(price: Union[str, float]) -> float:
    """Format price to appropriate decimal places."""
    try:
        return round(float(price), 8)
    except (ValueError, TypeError):
        return 0.0


def format_quantity(quantity: Union[str, float]) -> float:
    """Format quantity to appropriate decimal places."""
    try:
        return round(float(quantity), 8)
    except (ValueError, TypeError):
        return 0.0


