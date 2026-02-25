import asyncio
import json
import urllib.request
import urllib.error
from .base import BaseFetcher

class FinnhubFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        if not api_key:
            raise ValueError(f"[{name}] Finnhub API requires a valid api_key")
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://finnhub.io/api/v1/quote?symbol={self.symbol}&token={self.api_key}"
        
        def fetch():
            with urllib.request.urlopen(url, timeout=10) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        
        c_val = data.get("c")
        dp_val = data.get("dp")
        
        return {
            "price": float(c_val) if c_val is not None else 0.0,
            "change": float(dp_val) if dp_val is not None else 0.0,
            "open": float(data.get("o", 0.0)),
            "high": float(data.get("h", 0.0)),
            "low": float(data.get("l", 0.0)),
            "close": float(c_val) if c_val is not None else 0.0
        }
