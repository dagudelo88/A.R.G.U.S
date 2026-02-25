import asyncio
import json
import urllib.request
from .base import BaseFetcher

class CoinMarketCapFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str = ""):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest?symbol={self.symbol}"
        
        def fetch():
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            if self.api_key:
                req.add_header("X-CMC_PRO_API_KEY", self.api_key)
            with urllib.request.urlopen(req, timeout=5) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        
        if "data" not in data or not data["data"]:
            raise ValueError(f"CoinMarketCap missing data for {self.symbol}")
            
        # The pro-api often returns data keyed by the symbol. 
        if self.symbol in data["data"]:
            coin_data = data["data"][self.symbol]["quote"]["USD"]
        else:
            # Fallback for weird ID-based dictionaries
            first_key = list(data["data"].keys())[0]
            coin_data = data["data"][first_key]["quote"]["USD"]
        return {
            "price": float(coin_data.get("price", 0.0)),
            "volume": float(coin_data.get("volume_24h", 0.0)),
            "change": float(coin_data.get("percent_change_24h", 0.0))
        }
