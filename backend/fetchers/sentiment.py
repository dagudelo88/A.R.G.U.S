import asyncio
from .base import BaseFetcher

class SentimentFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, asset: str, api_key: str):
        super().__init__(name, is_vital)
        self.asset = asset.upper()
        self.api_key = api_key
        # Could connect to LunarCrush, alternative.me, or use Scrape.do for scraping CoinMarketCap
        
    async def fetch_data(self) -> dict:
        """Fetch general market sentiment or asset-specific sentiment index using Scrape.do"""
        if not self.api_key or len(self.api_key) < 5:
            return {"price": 0.0, "change": 0.0}
            
        def fetch():
            try:
                import urllib.request
                import urllib.parse
                import json
                
                # Target CoinMarketCap via Scrape.do for the specific asset
                target_url = f"https://coinmarketcap.com/currencies/{self.asset.lower().replace('usdt', '')}/"
                
                # Scrape.do API endpoint building
                params = {
                    "token": self.api_key,
                    "url": target_url,
                    "render_js": "true",
                    "extract_rules": json.dumps({
                        "price": ".price-value",
                        "change_24h": ".price-change",
                        "market_cap": ".market-cap-value"
                    })
                }
                
                query_string = urllib.parse.urlencode(params)
                scrape_url = f"https://api.scrape.do/?{query_string}"
                
                req = urllib.request.Request(scrape_url)
                with urllib.request.urlopen(req, timeout=15) as response:
                    data = json.loads(response.read().decode())
                    
                    # If scraping was successful, extract the deeply nested scraped data
                    if "price" in data:
                        # Clean up formatting (e.g. "$64,000" -> 64000.0)
                        raw_price = data.get("price", ["0"])[0].replace("$", "").replace(",", "")
                        raw_change = data.get("change_24h", ["0"])[0].replace("%", "")
                        
                        return {
                            "price": float(raw_price) if raw_price else 0.0,
                            "change": float(raw_change) if raw_change else 0.0
                        }
                    
                    # Fallback default if scraping fails to find the exact DOM elements
                    return {"price": 50.0, "change": 0.0}
                    
            except Exception as e:
                import logging
                logging.error(f"Scrape.do Error [{self.name}]: {e}")
                return {"price": 0.0, "change": 0.0}

        return await asyncio.to_thread(fetch)
