# Binance Data API

This project provides a FastAPI-based REST API for retrieving Binance trading data stored in your AWS EC2 server database. The API includes rate limiting, pagination, and chunked data downloads.

## Features

- **RESTful API** with automatic documentation
- **Rate limiting** to prevent server overload
- **Pagination** for handling large datasets
- **Filtering** by symbol, timestamp, price ranges, etc.
- **Chunked downloads** for efficient data transfer
- **Optional API key** and opt-in CORS
- **Health monitoring** and statistics endpoints

## API Endpoints

### Core Endpoints

- `GET /` - API information and available endpoints
- `GET /health` - Health check endpoint (10 requests/minute)
- `GET /stats` - Database statistics (5 requests/minute)

### Data Endpoints

- `GET /orderbook` - Get order book data with pagination (20 requests/minute)
- `GET /trades` - Get trades data with pagination (20 requests/minute)

### Interactive Documentation

- `GET /docs` - Swagger UI documentation
- `GET /redoc` - ReDoc documentation

## Setup Instructions

### On AWS EC2 Server

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment (Optional)**
   Create a `.env` file with custom settings:
   ```bash
   API_HOST=0.0.0.0
   API_PORT=8000
   API_KEY=            # openssl rand -hex 32
   DEFAULT_RATE_LIMIT=20/minute
   MAX_PAGE_SIZE=1000
   CORS_ORIGINS=       # comma-separated origins; empty blocks cross-origin browsers
   ```

3. **Start the API Server**
   
   **Linux/Mac:**
   ```bash
   chmod +x start_api_server.sh
   ./start_api_server.sh
   ```
   
   **Windows:**
   ```batch
   start_api_server.bat
   ```
   
   **Manual start:**
   ```bash
   python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
   ```

4. **Configure EC2 Security Group**
   - Add inbound rule for port 8000
   - Source: your IP address only
   - Protocol: TCP

5. **Access the API**
   - Health check: `http://your-ec2-ip:8000/health`
   - Documentation: `http://your-ec2-ip:8000/docs`
   - Statistics: `http://your-ec2-ip:8000/stats`

### On Local PC (Client)

1. **Install Client Dependencies**
   ```bash
   pip install aiohttp
   ```

2. **Use the API Client**
   
   **Check server health:**
   ```bash
   python api_client.py --url http://your-ec2-ip:8000 --action health
   ```
   
   **Get database statistics:**
   ```bash
   python api_client.py --url http://your-ec2-ip:8000 --action stats
   ```
   
   **Download all order book data:**
   ```bash
   python api_client.py --url http://your-ec2-ip:8000 --action download-orderbook --output orderbook.csv
   ```
   
   **Download trades data with filters:**
   ```bash
   python api_client.py --url http://your-ec2-ip:8000 --action download-trades \
     --symbol BTCUSDT --start-timestamp 1697270400 --output btc_trades.csv
   ```

## API Usage Examples

### Get Order Book Data

```bash
curl "http://your-ec2-ip:8000/orderbook?page=1&page_size=100&symbol=BTCUSDT&side=bids"
```

### Get Trades Data

```bash
curl "http://your-ec2-ip:8000/trades?page=1&page_size=100&symbol=BTCUSDT&min_price=30000"
```

### Response Format

```json
{
  "data": [
    {
      "id": 1,
      "timestamp": 1697270400.123,
      "datetime": "2023-10-14T12:00:00.123000",
      "symbol": "BTCUSDT",
      "price": 30000.50,
      "quantity": 0.001
    }
  ],
  "total_count": 150000,
  "page": 1,
  "page_size": 100,
  "has_next": true,
  "has_previous": false
}
```

## Query Parameters

### Order Book Endpoint

- `page` (int): Page number (default: 1)
- `page_size` (int): Records per page (max: 1000, default: 100)
- `symbol` (string): Filter by trading symbol
- `side` (string): Filter by side ("bids" or "asks")
- `start_timestamp` (float): Start timestamp filter
- `end_timestamp` (float): End timestamp filter
- `min_price` (float): Minimum price filter
- `max_price` (float): Maximum price filter

### Trades Endpoint

- `page` (int): Page number (default: 1)
- `page_size` (int): Records per page (max: 1000, default: 100)
- `symbol` (string): Filter by trading symbol
- `start_timestamp` (float): Start timestamp filter
- `end_timestamp` (float): End timestamp filter
- `min_price` (float): Minimum price filter
- `max_price` (float): Maximum price filter
- `buyer_is_maker` (bool): Filter by buyer is maker

## Rate Limiting

The API implements rate limiting to prevent abuse:

- **Health endpoint**: 10 requests per minute
- **Stats endpoint**: 5 requests per minute
- **Data endpoints**: 20 requests per minute

When rate limited (HTTP 429), the client should respect the `Retry-After` header.

## Client Features

The Python client (`api_client.py`) provides:

- **Automatic chunked downloads** with progress tracking
- **Rate limit handling** with automatic retries
- **CSV export** with proper formatting
- **Concurrent request management**
- **Error handling and recovery**

## Security Considerations

1. **Network Security**
   - Configure EC2 security groups properly
   - Consider using HTTPS in production
   - Restrict source IPs if possible

2. **API Security**
   - Rate limiting prevents abuse
   - Set `API_KEY`; `/stats`, `/orderbook` and `/trades` then require an `X-API-Key` header
   - The client reads `API_KEY` from its environment and sends it for you
   - Traffic is plain HTTP, so put a TLS proxy in front before sending the key over the internet
   - Monitor API usage and logs

3. **Data Security**
   - Ensure database backups
   - Monitor disk space usage
   - Consider data retention policies

## Troubleshooting

### Common Issues

1. **Connection refused**
   - Check if server is running: `netstat -tlnp | grep 8000`
   - Verify EC2 security group settings
   - Check firewall rules

2. **Rate limited**
   - Wait for rate limit to reset
   - Reduce request frequency
   - Use larger page sizes for downloads

3. **Database errors**
   - Check database file permissions
   - Verify disk space availability
   - Check database integrity

### Monitoring

Monitor the API server with:
```bash
# Check server status
curl http://your-ec2-ip:8000/health

# Monitor server logs
tail -f logs/app.log

# Check system resources
top
df -h
```

## Performance Tips

1. **For large downloads:**
   - Use maximum page size (1000)
   - Download during off-peak hours
   - Use filtering to reduce data volume

2. **For better performance:**
   - Keep page sizes reasonable (100-1000)
   - Use timestamp filters for recent data
   - Consider caching frequently accessed data

3. **Server optimization:**
   - Monitor memory usage
   - Tune SQLite PRAGMA settings
   - Consider database vacuuming

## Development

To extend the API:

1. **Add new endpoints** in `api_server.py`
2. **Update rate limits** in endpoint decorators
3. **Add new filters** in query parameters
4. **Extend client** in `api_client.py`

The API uses FastAPI, which provides automatic:
- Request/response validation
- API documentation
- Error handling
- Type hints support