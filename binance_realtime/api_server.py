"""
FastAPI server for retrieving Binance trading data with rate limiting and pagination.
"""

import logging
import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from config.api_settings import APISettings
from config.settings import Settings
from database.connection import db_connection
from database.models import DatabaseInitializer

logger = logging.getLogger(__name__)

# Rate limiter setup
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create the tables so queries work before the collector has ever run."""
    Settings.ensure_directories()
    DatabaseInitializer.initialize_database(db_connection.get_connection())
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Binance Data API",
    description="API for retrieving Binance trading data with rate limiting",
    version="1.0.0",
)

# Add middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
app.add_middleware(SlowAPIMiddleware)

# CORS is off unless origins are listed in CORS_ORIGINS. Auth uses a header, never cookies.
if APISettings.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=APISettings.CORS_ORIGINS,
        allow_methods=["GET"],
        allow_headers=["X-API-Key"],
    )

if not APISettings.API_KEY:
    logger.warning("API_KEY is not set: data endpoints are open to anyone who can reach the server")


def require_api_key(request: Request) -> None:
    """Reject the request unless it carries the configured API key (no-op if none is set)."""
    if not APISettings.API_KEY:
        return
    supplied = request.headers.get("X-API-Key", "")
    if not secrets.compare_digest(supplied.encode(), APISettings.API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# Pydantic models for request/response
class DataResponse(BaseModel):
    data: list[dict[str, Any]]
    total_count: int
    page: int
    page_size: int
    has_next: bool
    has_previous: bool


class StatsResponse(BaseModel):
    order_book_count: int
    trades_count: int
    oldest_timestamp: float | None
    newest_timestamp: float | None
    symbols: list[str]


# Helper functions
def get_db_connection():
    """Get database connection."""
    return db_connection.get_connection()


def convert_timestamp_to_datetime(timestamp: float) -> str:
    """Convert timestamp to readable datetime string."""
    return datetime.fromtimestamp(timestamp).isoformat()


# API endpoints
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Binance Data API",
        "version": "1.0.0",
        "endpoints": {
            "/stats": "Get database statistics",
            "/orderbook": "Get order book data",
            "/trades": "Get trades data",
            "/health": "Health check",
        },
    }


@app.get("/health")
@limiter.limit(APISettings.HEALTH_RATE_LIMIT)
async def health_check(request: Request):
    """Health check endpoint."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logger.exception("Database connection failed")
        raise HTTPException(status_code=503, detail="Database unavailable") from e


@app.get("/stats", response_model=StatsResponse)
@limiter.limit(APISettings.STATS_RATE_LIMIT)
async def get_stats(request: Request):
    """Get database statistics."""
    require_api_key(request)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Get order book count
        cursor.execute("SELECT COUNT(*) FROM order_book")
        order_book_count = cursor.fetchone()[0]

        # Get trades count
        cursor.execute("SELECT COUNT(*) FROM trades")
        trades_count = cursor.fetchone()[0]

        # Get timestamp range from order_book
        cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM order_book")
        ob_min, ob_max = cursor.fetchone()

        # Get timestamp range from trades
        cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM trades")
        trade_min, trade_max = cursor.fetchone()

        # Get overall timestamp range
        oldest_timestamp = (
            min(filter(None, [ob_min, trade_min])) if any([ob_min, trade_min]) else None
        )
        newest_timestamp = (
            max(filter(None, [ob_max, trade_max])) if any([ob_max, trade_max]) else None
        )

        # Get unique symbols
        cursor.execute(
            "SELECT DISTINCT symbol FROM order_book UNION SELECT DISTINCT symbol FROM trades"
        )
        symbols = [row[0] for row in cursor.fetchall()]

        return StatsResponse(
            order_book_count=order_book_count,
            trades_count=trades_count,
            oldest_timestamp=oldest_timestamp,
            newest_timestamp=newest_timestamp,
            symbols=symbols,
        )
    except Exception as e:
        logger.exception("Error retrieving stats")
        raise HTTPException(status_code=500, detail="Error retrieving stats") from e


@app.get("/orderbook", response_model=DataResponse)
@limiter.limit(APISettings.DEFAULT_RATE_LIMIT)
async def get_orderbook_data(
    request: Request,
    page: int = Query(1, ge=1, le=10**12, description="Page number (starting from 1)"),
    page_size: int = Query(
        APISettings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=APISettings.MAX_PAGE_SIZE,
        description="Number of records per page",
    ),
    symbol: str | None = Query(None, description="Filter by symbol"),
    side: str | None = Query(None, description="Filter by side (bids/asks)"),
    start_timestamp: float | None = Query(None, description="Start timestamp filter"),
    end_timestamp: float | None = Query(None, description="End timestamp filter"),
    min_price: float | None = Query(None, description="Minimum price filter"),
    max_price: float | None = Query(None, description="Maximum price filter"),
):
    """Get order book data with pagination and filtering."""
    require_api_key(request)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Build query with filters
        where_conditions = []
        params: list[object] = []

        if symbol:
            where_conditions.append("symbol = ?")
            params.append(symbol.upper())

        if side:
            where_conditions.append("side = ?")
            # Rows are stored as "bid"/"ask"; the documented values are "bids"/"asks".
            params.append(side.lower().removesuffix("s"))

        if start_timestamp:
            where_conditions.append("timestamp >= ?")
            params.append(start_timestamp)

        if end_timestamp:
            where_conditions.append("timestamp <= ?")
            params.append(end_timestamp)

        if min_price:
            where_conditions.append("price >= ?")
            params.append(min_price)

        if max_price:
            where_conditions.append("price <= ?")
            params.append(max_price)

        where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

        # Get total count
        count_query = f"SELECT COUNT(*) FROM order_book{where_clause}"
        cursor.execute(count_query, params)
        total_count = cursor.fetchone()[0]

        # Calculate offset
        offset = (page - 1) * page_size

        # Get paginated data
        data_query = f"""
            SELECT id, timestamp, event_time, symbol, side, price, quantity, update_id
            FROM order_book{where_clause}
            ORDER BY timestamp DESC, id DESC
            LIMIT ? OFFSET ?
        """
        cursor.execute(data_query, params + [page_size, offset])

        rows = cursor.fetchall()
        data = []
        for row in rows:
            data.append(
                {
                    "id": row[0],
                    "timestamp": row[1],
                    "datetime": convert_timestamp_to_datetime(row[1]),
                    "event_time": row[2],
                    "symbol": row[3],
                    "side": row[4],
                    "price": row[5],
                    "quantity": row[6],
                    "update_id": row[7],
                }
            )

        has_next = offset + page_size < total_count
        has_previous = page > 1

        return DataResponse(
            data=data,
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_next=has_next,
            has_previous=has_previous,
        )
    except Exception as e:
        logger.exception("Error retrieving order book data")
        raise HTTPException(status_code=500, detail="Error retrieving order book data") from e


@app.get("/trades", response_model=DataResponse)
@limiter.limit(APISettings.DEFAULT_RATE_LIMIT)
async def get_trades_data(
    request: Request,
    page: int = Query(1, ge=1, le=10**12, description="Page number (starting from 1)"),
    page_size: int = Query(
        APISettings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=APISettings.MAX_PAGE_SIZE,
        description="Number of records per page",
    ),
    symbol: str | None = Query(None, description="Filter by symbol"),
    start_timestamp: float | None = Query(None, description="Start timestamp filter"),
    end_timestamp: float | None = Query(None, description="End timestamp filter"),
    min_price: float | None = Query(None, description="Minimum price filter"),
    max_price: float | None = Query(None, description="Maximum price filter"),
    buyer_is_maker: bool | None = Query(None, description="Filter by buyer is maker"),
):
    """Get trades data with pagination and filtering."""
    require_api_key(request)
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Build query with filters
        where_conditions = []
        params: list[object] = []

        if symbol:
            where_conditions.append("symbol = ?")
            params.append(symbol.upper())

        if start_timestamp:
            where_conditions.append("timestamp >= ?")
            params.append(start_timestamp)

        if end_timestamp:
            where_conditions.append("timestamp <= ?")
            params.append(end_timestamp)

        if min_price:
            where_conditions.append("price >= ?")
            params.append(min_price)

        if max_price:
            where_conditions.append("price <= ?")
            params.append(max_price)

        if buyer_is_maker is not None:
            where_conditions.append("buyer_is_maker = ?")
            params.append(buyer_is_maker)

        where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

        # Get total count
        count_query = f"SELECT COUNT(*) FROM trades{where_clause}"
        cursor.execute(count_query, params)
        total_count = cursor.fetchone()[0]

        # Calculate offset
        offset = (page - 1) * page_size

        # Get paginated data
        data_query = f"""
            SELECT id, timestamp, event_time, symbol, trade_id, price, quantity,
                   buyer_is_maker, first_trade_id, last_trade_id
            FROM trades{where_clause}
            ORDER BY timestamp DESC, id DESC
            LIMIT ? OFFSET ?
        """
        cursor.execute(data_query, params + [page_size, offset])

        rows = cursor.fetchall()
        data = []
        for row in rows:
            data.append(
                {
                    "id": row[0],
                    "timestamp": row[1],
                    "datetime": convert_timestamp_to_datetime(row[1]),
                    "event_time": row[2],
                    "symbol": row[3],
                    "trade_id": row[4],
                    "price": row[5],
                    "quantity": row[6],
                    "buyer_is_maker": bool(row[7]),
                    "first_trade_id": row[8],
                    "last_trade_id": row[9],
                }
            )

        has_next = offset + page_size < total_count
        has_previous = page > 1

        return DataResponse(
            data=data,
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_next=has_next,
            has_previous=has_previous,
        )
    except Exception as e:
        logger.exception("Error retrieving trades data")
        raise HTTPException(status_code=500, detail="Error retrieving trades data") from e


if __name__ == "__main__":
    uvicorn.run(app, host=APISettings.HOST, port=APISettings.PORT)
