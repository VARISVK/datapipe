"""
Client for consuming Binance data API with chunked downloads and rate limiting.
"""
import asyncio
import aiohttp
import json
import time
import csv
import os
from datetime import datetime
from typing import Optional, Dict, Any, List
import argparse


class BinanceDataClient:
    """Client for downloading data from Binance Data API."""
    
    def __init__(self, base_url: str, max_concurrent_requests: int = 5):
        self.base_url = base_url.rstrip('/')
        self.session = None
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)
        
    async def __aenter__(self):
        """Async context manager entry."""
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(timeout=timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make an HTTP request with rate limiting."""
        async with self.semaphore:
            url = f"{self.base_url}/{endpoint.lstrip('/')}"
            
            try:
                async with self.session.get(url, params=params) as response:
                    if response.status == 429:  # Rate limited
                        retry_after = int(response.headers.get('Retry-After', 60))
                        print(f"Rate limited. Waiting {retry_after} seconds...")
                        await asyncio.sleep(retry_after)
                        return await self._make_request(endpoint, params)
                    
                    response.raise_for_status()
                    return await response.json()
                    
            except aiohttp.ClientError as e:
                print(f"Request failed: {e}")
                raise
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get database statistics."""
        return await self._make_request("/stats")
    
    async def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        return await self._make_request("/health")
    
    async def get_orderbook_data(
        self,
        page: int = 1,
        page_size: int = 100,
        symbol: Optional[str] = None,
        side: Optional[str] = None,
        start_timestamp: Optional[float] = None,
        end_timestamp: Optional[float] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None
    ) -> Dict[str, Any]:
        """Get order book data with filters."""
        params = {"page": page, "page_size": page_size}
        
        if symbol:
            params["symbol"] = symbol
        if side:
            params["side"] = side
        if start_timestamp:
            params["start_timestamp"] = start_timestamp
        if end_timestamp:
            params["end_timestamp"] = end_timestamp
        if min_price:
            params["min_price"] = min_price
        if max_price:
            params["max_price"] = max_price
        
        return await self._make_request("/orderbook", params)
    
    async def get_trades_data(
        self,
        page: int = 1,
        page_size: int = 100,
        symbol: Optional[str] = None,
        start_timestamp: Optional[float] = None,
        end_timestamp: Optional[float] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        buyer_is_maker: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Get trades data with filters."""
        params = {"page": page, "page_size": page_size}
        
        if symbol:
            params["symbol"] = symbol
        if start_timestamp:
            params["start_timestamp"] = start_timestamp
        if end_timestamp:
            params["end_timestamp"] = end_timestamp
        if min_price:
            params["min_price"] = min_price
        if max_price:
            params["max_price"] = max_price
        if buyer_is_maker is not None:
            params["buyer_is_maker"] = buyer_is_maker
        
        return await self._make_request("/trades", params)
    
    async def download_all_orderbook_data(
        self,
        output_file: str,
        page_size: int = 1000,
        **filters
    ) -> None:
        """Download all order book data in chunks and save to CSV."""
        print("Starting order book data download...")
        
        # Get first page to determine total count
        first_page = await self.get_orderbook_data(page=1, page_size=page_size, **filters)
        total_count = first_page["total_count"]
        total_pages = (total_count + page_size - 1) // page_size
        
        print(f"Total records: {total_count}")
        print(f"Total pages: {total_pages}")
        print(f"Page size: {page_size}")
        
        # Prepare CSV file
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            if first_page["data"]:
                # Write header
                fieldnames = first_page["data"][0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                # Write first page data
                writer.writerows(first_page["data"])
                downloaded = len(first_page["data"])
                
                print(f"Downloaded page 1/{total_pages} ({downloaded}/{total_count} records)")
                
                # Download remaining pages
                for page in range(2, total_pages + 1):
                    try:
                        data = await self.get_orderbook_data(
                            page=page, 
                            page_size=page_size, 
                            **filters
                        )
                        writer.writerows(data["data"])
                        downloaded += len(data["data"])
                        
                        print(f"Downloaded page {page}/{total_pages} ({downloaded}/{total_count} records)")
                        
                        # Small delay to be respectful to the server
                        await asyncio.sleep(0.1)
                        
                    except Exception as e:
                        print(f"Error downloading page {page}: {e}")
                        break
        
        print(f"Download completed! Data saved to: {output_file}")
    
    async def download_all_trades_data(
        self,
        output_file: str,
        page_size: int = 1000,
        **filters
    ) -> None:
        """Download all trades data in chunks and save to CSV."""
        print("Starting trades data download...")
        
        # Get first page to determine total count
        first_page = await self.get_trades_data(page=1, page_size=page_size, **filters)
        total_count = first_page["total_count"]
        total_pages = (total_count + page_size - 1) // page_size
        
        print(f"Total records: {total_count}")
        print(f"Total pages: {total_pages}")
        print(f"Page size: {page_size}")
        
        # Prepare CSV file
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            if first_page["data"]:
                # Write header
                fieldnames = first_page["data"][0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                # Write first page data
                writer.writerows(first_page["data"])
                downloaded = len(first_page["data"])
                
                print(f"Downloaded page 1/{total_pages} ({downloaded}/{total_count} records)")
                
                # Download remaining pages
                for page in range(2, total_pages + 1):
                    try:
                        data = await self.get_trades_data(
                            page=page, 
                            page_size=page_size, 
                            **filters
                        )
                        writer.writerows(data["data"])
                        downloaded += len(data["data"])
                        
                        print(f"Downloaded page {page}/{total_pages} ({downloaded}/{total_count} records)")
                        
                        # Small delay to be respectful to the server
                        await asyncio.sleep(0.1)
                        
                    except Exception as e:
                        print(f"Error downloading page {page}: {e}")
                        break
        
        print(f"Download completed! Data saved to: {output_file}")


# CLI interface
async def main():
    parser = argparse.ArgumentParser(description="Binance Data API Client")
    parser.add_argument("--url", required=True, help="API base URL (e.g., http://your-ec2-instance:8000)")
    parser.add_argument("--action", choices=["stats", "health", "download-orderbook", "download-trades"], 
                       required=True, help="Action to perform")
    parser.add_argument("--output", help="Output file path for downloads")
    parser.add_argument("--symbol", help="Filter by symbol")
    parser.add_argument("--start-timestamp", type=float, help="Start timestamp filter")
    parser.add_argument("--end-timestamp", type=float, help="End timestamp filter")
    parser.add_argument("--min-price", type=float, help="Minimum price filter")
    parser.add_argument("--max-price", type=float, help="Maximum price filter")
    parser.add_argument("--side", choices=["bids", "asks"], help="Order book side filter")
    parser.add_argument("--buyer-is-maker", type=bool, help="Buyer is maker filter for trades")
    parser.add_argument("--page-size", type=int, default=1000, help="Page size for downloads")
    
    args = parser.parse_args()
    
    async with BinanceDataClient(args.url) as client:
        try:
            if args.action == "stats":
                stats = await client.get_stats()
                print("Database Statistics:")
                print(json.dumps(stats, indent=2))
                
            elif args.action == "health":
                health = await client.health_check()
                print("Health Check:")
                print(json.dumps(health, indent=2))
                
            elif args.action == "download-orderbook":
                if not args.output:
                    args.output = f"downloads/orderbook_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                
                filters = {}
                if args.symbol:
                    filters["symbol"] = args.symbol
                if args.start_timestamp:
                    filters["start_timestamp"] = args.start_timestamp
                if args.end_timestamp:
                    filters["end_timestamp"] = args.end_timestamp
                if args.min_price:
                    filters["min_price"] = args.min_price
                if args.max_price:
                    filters["max_price"] = args.max_price
                if args.side:
                    filters["side"] = args.side
                
                await client.download_all_orderbook_data(
                    args.output, 
                    page_size=args.page_size,
                    **filters
                )
                
            elif args.action == "download-trades":
                if not args.output:
                    args.output = f"downloads/trades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                
                filters = {}
                if args.symbol:
                    filters["symbol"] = args.symbol
                if args.start_timestamp:
                    filters["start_timestamp"] = args.start_timestamp
                if args.end_timestamp:
                    filters["end_timestamp"] = args.end_timestamp
                if args.min_price:
                    filters["min_price"] = args.min_price
                if args.max_price:
                    filters["max_price"] = args.max_price
                if args.buyer_is_maker is not None:
                    filters["buyer_is_maker"] = args.buyer_is_maker
                
                await client.download_all_trades_data(
                    args.output, 
                    page_size=args.page_size,
                    **filters
                )
                
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())