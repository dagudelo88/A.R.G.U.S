import asyncio
from .base import BaseFetcher
import urllib.parse
import urllib.request
import json
import logging

class GoogleTrendsFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, keyword: str, api_key: str):
        super().__init__(name, is_vital)
        self.keyword = keyword
        self.api_key = api_key
        # Real-time search configuration for SerpApi
        
    async def fetch_data(self) -> dict:
        if not self.api_key or len(self.api_key) < 10:
            return {"price": 0.0, "change": 0.0}
            
        encoded_keyword = urllib.parse.quote_plus(self.keyword)
        url = f"https://serpapi.com/search.json?engine=google_trends&q={encoded_keyword}&data_type=TIMESERIES&api_key={self.api_key}"
        
        def fetch():
            try:
                req = urllib.request.Request(url)
                with urllib.request.urlopen(req, timeout=8) as response:
                    data = json.loads(response.read().decode())
                    timeline = data.get("interest_over_time", {}).get("timeline_data", [])
                    
                    if not timeline or len(timeline) < 2:
                        return {"price": 0.0, "change": 0.0}
                        
                    # Extract recent volume values
                    current_val = timeline[-1].get("values", [{}])[0].get("extracted_value", 0)
                    prev_val = timeline[-2].get("values", [{}])[0].get("extracted_value", 0)
                    
                    return {
                        "price": float(current_val),
                        "change": float(current_val) - float(prev_val)
                    }
            except Exception as e:
                logging.error(f"SerpApi Error [{self.name}]: {e}")
                return {"price": 0.0, "change": 0.0}
                
        return await asyncio.to_thread(fetch)
