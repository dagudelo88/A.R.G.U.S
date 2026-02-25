import asyncio
import json
import urllib.request
from .base import BaseFetcher

class WhaleAlertFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, api_key: str):
        super().__init__(name, is_vital)
        if not api_key:
            raise ValueError(f"[{name}] WhaleAlert API requires a valid api_key")
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        # Minimum value 500k USD default tracking
        url = f"https://api.whale-alert.io/v1/transactions?api_key={self.api_key}&min_value=500000"
        
        def fetch():
            # Use a User-Agent to prevent 403s
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        txs = data.get("transactions", [])
        
        if not txs:
            return {"whale_count": 0, "largest_tx_usd": 0.0}
            
        largest = max(txs, key=lambda x: x.get("amount_usd", 0))
        return {
            "whale_count": len(txs),
            "largest_tx_usd": float(largest.get("amount_usd", 0))
        }
