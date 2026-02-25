import asyncio
import json
import urllib.request
from .base import BaseFetcher

class AlphaVantageFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        if not api_key:
            raise ValueError(f"[{name}] AlphaVantage requires a valid api_key")
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={self.symbol}&apikey={self.api_key}"
        
        def fetch():
            with urllib.request.urlopen(url, timeout=5) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        
        quote = data.get("Global Quote", {})
        if not quote:
            return {"price": 0.0, "change": 0.0}
            
        price = quote.get("05. price", "0.0")
        change_pct = quote.get("10. change percent", "0.0%").replace("%", "")
        
        return {
            "price": float(price) if price else 0.0,
            "change": float(change_pct) if change_pct else 0.0
        }
