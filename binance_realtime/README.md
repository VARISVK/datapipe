# Binance Real-time Data Collection

A Python application for collecting real-time order book depth and trade data from Binance Futures via WebSocket connections.

## Features

- **Real-time Order Book Data**: Collects bid/ask depth updates every 100ms
- **Real-time Trade Data**: Captures aggregate trade information
- **Thread-safe Database**: SQLite with thread-local connections
- **Buffered Inserts**: Batch processing for optimal performance
- **Comprehensive Logging**: Console and file logging with configurable levels
- **Configurable**: Environment-based configuration
- **Error Handling**: Robust error handling with automatic reconnection

## Project Structure

```
binance_realtime/
├── config/              # collector and API settings
├── database/            # SQLite connection, schema and writes
├── websocket_clients/   # order book and trade streams
├── utils/               # logging and small helpers
├── tests/               # pytest suite (no network access needed)
├── main.py              # collector entry point
├── api_server.py        # REST API over the collected data
├── api_client.py        # download client (CSV export)
├── check_db.py          # inspect the database
└── clear_db.py          # delete all collected rows
```

See [API_README.md](API_README.md) for the API and [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
for running it on EC2.

## Installation

Requires Python 3.10 or newer.

```bash
cd binance_realtime
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Configuration

All settings are environment variables, read from `.env`.

| Variable | Default | Used by | Description |
|----------|---------|---------|-------------|
| `DB_PATH` | `data/binance_data.db` | both | SQLite database file |
| `SYMBOL` | `btcusdt` | collector | Trading pair. Use a separate `DB_PATH` per symbol |
| `LOG_LEVEL` | `INFO` | collector | Console log level; the log file always gets DEBUG |
| `API_KEY` | unset | API, client | When set, data endpoints require it as `X-API-Key` |
| `API_HOST` / `API_PORT` | `0.0.0.0` / `8000` | API (`python api_server.py`) | Listen address |
| `CORS_ORIGINS` | empty | API | Comma-separated browser origins to allow |
| `DEFAULT_RATE_LIMIT` | `20/minute` | API | Limit for `/orderbook` and `/trades` |
| `STATS_RATE_LIMIT` | `5/minute` | API | Limit for `/stats` |
| `HEALTH_RATE_LIMIT` | `10/minute` | API | Limit for `/health` |
| `DEFAULT_PAGE_SIZE` / `MAX_PAGE_SIZE` | `100` / `1000` | API | Pagination |

No Binance API key is needed: only public market streams are used.

## Usage

```bash
python main.py                                                # collect data
python -m uvicorn api_server:app --host 127.0.0.1 --port 8000 # serve it
python check_db.py --limit 5                                  # inspect it
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
ruff check . && ruff format --check .
```

### Expected Output

```
2024-01-01 12:00:00 - BinanceCollector - INFO - Starting Binance real-time data collection...
2024-01-01 12:00:00 - BinanceCollector - INFO - Symbol: BTCUSDT
2024-01-01 12:00:00 - BinanceCollector - INFO - Database: data/binance_data.db
2024-01-01 12:00:00 - BinanceCollector - INFO - Log file: logs/app.log
2024-01-01 12:00:00 - BinanceCollector - INFO - Database initialized successfully
2024-01-01 12:00:00 - BinanceCollector - INFO - Started data collection for BTCUSDT
2024-01-01 12:00:00 - BinanceCollector - INFO - Order book stream: wss://fstream.binance.com/public/ws/btcusdt@depth@100ms
2024-01-01 12:00:00 - BinanceCollector - INFO - Trades stream: wss://fstream.binance.com/market/ws/btcusdt@aggTrade
2024-01-01 12:00:00 - WebSocket.OrderBook - INFO - WebSocket connection opened for OrderBook
2024-01-01 12:00:00 - WebSocket.Trades - INFO - WebSocket connection opened for Trades
2024-01-01 12:00:00 - BinanceCollector - INFO - Data collection started successfully!
2024-01-01 12:00:00 - BinanceCollector - INFO - Press Ctrl+C to stop...
2024-01-01 12:00:01 - WebSocket.Trades - INFO - Trade #1: BTCUSDT BUY 0.5 @ 50000.00 (ID: 123456)
```

### Stopping the Application

Press `Ctrl+C` to gracefully stop the application. The application will:
- Close WebSocket connections
- Flush remaining buffer data to database
- Close database connections
- Save logs

## Database Schema

### Order Book Table (`order_book`)

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PRIMARY KEY | Auto-increment ID |
| timestamp | REAL | Unix timestamp when received |
| event_time | INTEGER | Binance event time |
| symbol | TEXT | Trading pair symbol |
| side | TEXT | 'bid' or 'ask' |
| price | REAL | Price level |
| quantity | REAL | Quantity at price level |
| update_id | INTEGER | Binance update ID |

### Trades Table (`trades`)

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PRIMARY KEY | Auto-increment ID |
| timestamp | REAL | Unix timestamp when received |
| event_time | INTEGER | Binance event time |
| symbol | TEXT | Trading pair symbol |
| trade_id | INTEGER UNIQUE | Binance aggregate trade ID |
| price | REAL | Trade price |
| quantity | REAL | Trade quantity |
| buyer_is_maker | BOOLEAN | True if sell, false if buy |
| first_trade_id | INTEGER | First trade ID in aggregate |
| last_trade_id | INTEGER | Last trade ID in aggregate |

## Performance Features

- **Buffered Inserts**: Order book data is buffered and inserted in batches for better performance
- **Thread-safe Database**: Uses thread-local connections for concurrent access
- **Automatic Reconnection**: WebSocket connections reconnect after a drop (up to 5 attempts in a row)
- **WAL Mode**: SQLite database uses WAL mode for better concurrent access

## Logging

The application provides comprehensive logging:

- **Console Output**: INFO level and above
- **File Output**: DEBUG level and above (saved to `logs/app.log`)
- **Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`

## Error Handling

- **WebSocket Errors**: Up to 5 reconnect attempts, 5 seconds apart
- **Database Errors**: Logged but don't crash the application
- **Message Processing**: Invalid messages are logged and skipped
- **Graceful Shutdown**: Proper cleanup on application exit

## Binance API Endpoints

### WebSocket Streams

1. **Order Book Depth Stream**:
   - URL: `wss://fstream.binance.com/public/ws/{symbol}@depth@100ms`
   - Updates every 100ms
   - Provides bid/ask depth updates

2. **Aggregate Trade Stream**:
   - URL: `wss://fstream.binance.com/market/ws/{symbol}@aggTrade`
   - Real-time trade data
   - Provides trade price, quantity, and side information

## Troubleshooting

### Common Issues

1. **Connection Errors**: Check internet connection and Binance API status
2. **Database Errors**: Ensure write permissions for the data directory
3. **Memory Usage**: Large buffers may increase memory usage; adjust `BATCH_SIZE` if needed

### Log Analysis

Check the log file (`logs/app.log`) for detailed error information and debugging output.

## License

This project is for educational and research purposes. Please ensure compliance with Binance's Terms of Service when using their API.
