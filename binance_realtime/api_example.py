"""
Example usage of the Binance Data API client.
This script demonstrates various ways to use the API.
"""
import asyncio
import json
from datetime import datetime, timedelta
from api_client import BinanceDataClient


async def example_usage():
    """Demonstrate various API client features."""
    
    # Replace with your EC2 instance IP and port
    api_url = "http://your-ec2-ip:8000"
    
    async with BinanceDataClient(api_url) as client:
        
        print("=== Binance Data API Example Usage ===\n")
        
        # 1. Health check
        print("1. Checking API health...")
        try:
            health = await client.health_check()
            print(f"✓ API is healthy: {health['status']}")
        except Exception as e:
            print(f"✗ Health check failed: {e}")
            return
        
        # 2. Get database statistics
        print("\n2. Getting database statistics...")
        try:
            stats = await client.get_stats()
            print(f"✓ Order book records: {stats['order_book_count']:,}")
            print(f"✓ Trade records: {stats['trades_count']:,}")
            print(f"✓ Symbols: {', '.join(stats['symbols'])}")
            
            if stats['oldest_timestamp']:
                oldest = datetime.fromtimestamp(stats['oldest_timestamp'])
                newest = datetime.fromtimestamp(stats['newest_timestamp'])
                print(f"✓ Data range: {oldest} to {newest}")
        except Exception as e:
            print(f"✗ Stats failed: {e}")
        
        # 3. Get sample order book data
        print("\n3. Getting sample order book data...")
        try:
            orderbook = await client.get_orderbook_data(page=1, page_size=5)
            print(f"✓ Retrieved {len(orderbook['data'])} order book entries")
            print(f"✓ Total available: {orderbook['total_count']:,}")
            
            if orderbook['data']:
                sample = orderbook['data'][0]
                print(f"✓ Sample entry: {sample['symbol']} - {sample['side']} - ${sample['price']}")
        except Exception as e:
            print(f"✗ Order book query failed: {e}")
        
        # 4. Get sample trades data
        print("\n4. Getting sample trades data...")
        try:
            trades = await client.get_trades_data(page=1, page_size=5)
            print(f"✓ Retrieved {len(trades['data'])} trade entries")
            print(f"✓ Total available: {trades['total_count']:,}")
            
            if trades['data']:
                sample = trades['data'][0]
                print(f"✓ Sample trade: {sample['symbol']} - ${sample['price']} x {sample['quantity']}")
        except Exception as e:
            print(f"✗ Trades query failed: {e}")
        
        # 5. Filtered query example
        print("\n5. Getting filtered data (BTCUSDT bids only)...")
        try:
            filtered_data = await client.get_orderbook_data(
                page=1,
                page_size=3,
                symbol="BTCUSDT",
                side="bids"
            )
            print(f"✓ Retrieved {len(filtered_data['data'])} filtered entries")
            
            for entry in filtered_data['data']:
                print(f"  - {entry['datetime']}: ${entry['price']} x {entry['quantity']}")
        except Exception as e:
            print(f"✗ Filtered query failed: {e}")
        
        # 6. Time-based filtering example
        print("\n6. Getting recent data (last 24 hours)...")
        try:
            # Get data from last 24 hours
            yesterday = datetime.now() - timedelta(days=1)
            recent_timestamp = yesterday.timestamp()
            
            recent_trades = await client.get_trades_data(
                page=1,
                page_size=5,
                start_timestamp=recent_timestamp
            )
            print(f"✓ Retrieved {len(recent_trades['data'])} recent trades")
            
            if recent_trades['data']:
                for trade in recent_trades['data'][:3]:
                    print(f"  - {trade['datetime']}: {trade['symbol']} ${trade['price']}")
            else:
                print("  - No recent trades found (might need to adjust timestamp)")
        except Exception as e:
            print(f"✗ Recent data query failed: {e}")
        
        print("\n=== Example completed ===")
        print("\nTo download data to CSV files, use:")
        print(f"python api_client.py --url {api_url} --action download-orderbook --output orderbook.csv")
        print(f"python api_client.py --url {api_url} --action download-trades --output trades.csv")


if __name__ == "__main__":
    # Run the example
    asyncio.run(example_usage())