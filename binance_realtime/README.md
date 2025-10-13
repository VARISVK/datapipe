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
├── config/
│   ├── __init__.py
│   └── settings.py              # Configuration settings
├── database/
│   ├── __init__.py
│   ├── connection.py            # Thread-safe SQLite connection manager
│   ├── models.py                # Database table schemas
│   └── operations.py            # Database operations
├── websocket_clients/
│   ├── __init__.py
│   ├── client.py                # Base WebSocket client
│   ├── orderbook_stream.py      # Order book depth stream
│   └── trades_stream.py         # Trades stream
├── utils/
│   ├── __init__.py
│   ├── logger.py                # Logging configuration
│   └── helpers.py               # Utility functions
├── data/
│   └── binance_data.db          # SQLite database (auto-created)
├── logs/
│   └── app.log                  # Log file (auto-created)
├── main.py                      # Application entry point
├── requirements.txt             # Python dependencies
├── .env                         # Environment configuration
└── README.md                    # This file
```

## Installation

1. **Clone or download the project**
2. **Install dependencies**:
   ```bash
   cd binance_realtime
   pip install -r requirements.txt
   ```

## Configuration

Edit the `.env` file to configure the application:

```env
DB_PATH=data/binance_data.db
SYMBOL=btcusdt
LOG_LEVEL=INFO
```

### Configuration Options

- `DB_PATH`: Path to SQLite database file
- `SYMBOL`: Trading pair symbol (e.g., btcusdt, ethusdt)
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Usage

### Basic Usage

```bash
python main.py
```

### Expected Output

```
2024-01-01 12:00:00 - BinanceCollector - INFO - Starting Binance real-time data collection...
2024-01-01 12:00:00 - BinanceCollector - INFO - Symbol: BTCUSDT
2024-01-01 12:00:00 - BinanceCollector - INFO - Database: data/binance_data.db
2024-01-01 12:00:00 - BinanceCollector - INFO - Log file: logs/app.log
2024-01-01 12:00:00 - BinanceCollector - INFO - Database initialized successfully
2024-01-01 12:00:00 - BinanceCollector - INFO - Started data collection for BTCUSDT
2024-01-01 12:00:00 - BinanceCollector - INFO - Order book stream: wss://fstream.binance.com/ws/btcusdt@depth@100ms
2024-01-01 12:00:00 - BinanceCollector - INFO - Trades stream: wss://fstream.binance.com/ws/btcusdt@aggTrade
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
- **Automatic Reconnection**: WebSocket connections automatically reconnect on failure
- **WAL Mode**: SQLite database uses WAL mode for better concurrent access

## Logging

The application provides comprehensive logging:

- **Console Output**: INFO level and above
- **File Output**: DEBUG level and above (saved to `logs/app.log`)
- **Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`

## Error Handling

- **WebSocket Errors**: Automatic reconnection with exponential backoff
- **Database Errors**: Logged but don't crash the application
- **Message Processing**: Invalid messages are logged and skipped
- **Graceful Shutdown**: Proper cleanup on application exit

## Dependencies

- `websocket-client==1.6.4`: WebSocket client library
- `python-dotenv==1.0.0`: Environment variable management

## Binance API Endpoints

### WebSocket Streams

1. **Order Book Depth Stream**:
   - URL: `wss://fstream.binance.com/ws/{symbol}@depth@100ms`
   - Updates every 100ms
   - Provides bid/ask depth updates

2. **Aggregate Trade Stream**:
   - URL: `wss://fstream.binance.com/ws/{symbol}@aggTrade`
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
