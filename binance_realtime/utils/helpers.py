"""
Utility functions for data processing and formatting.
"""

import time


def format_number(value: str | float | int) -> float:
    """Convert string number to float, handling potential conversion errors."""
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def get_timestamp() -> float:
    """Get current Unix timestamp."""
    return time.time()


def format_trade_side(buyer_is_maker: bool) -> str:
    """Format trade side based on buyer_is_maker flag."""
    return "SELL" if buyer_is_maker else "BUY"
