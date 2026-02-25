import asyncio
import json
import urllib.request
import urllib.error
from .base import BaseFetcher

class BinanceFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str = ""):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={self.symbol}"
        req = urllib.request.Request(url)
            
        def fetch():
            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        return {
            "price": float(data.get("lastPrice", 0.0)),
            "change": float(data.get("priceChangePercent", 0.0)),
            "open": float(data.get("openPrice", 0.0)),
            "high": float(data.get("highPrice", 0.0)),
            "low": float(data.get("lowPrice", 0.0))
        }
