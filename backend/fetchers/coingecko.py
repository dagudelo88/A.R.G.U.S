import asyncio
import json
import urllib.request
from .base import BaseFetcher

class CoinGeckoFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, coin_id: str, api_key: str = ""):
        super().__init__(name, is_vital)
        self.coin_id = coin_id.lower()
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={self.coin_id}&vs_currencies=usd&include_24hr_vol=true&include_24hr_change=true"
        
        def fetch():
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            if self.api_key:
                req.add_header("x-cg-demo-api-key", self.api_key)
            with urllib.request.urlopen(req, timeout=5) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        
        if self.coin_id not in data:
            raise ValueError(f"CoinGecko missing data for {self.coin_id}")
            
        coin_data = data[self.coin_id]
        return {
            "price": float(coin_data.get("usd", 0.0)),
            "volume": float(coin_data.get("usd_24h_vol", 0.0)),
            "change": float(coin_data.get("usd_24h_change", 0.0))
        }
