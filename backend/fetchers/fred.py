import asyncio
import json
import urllib.request
import urllib.error
from .base import BaseFetcher

class FredFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, series_id: str, api_key: str):
        super().__init__(name, is_vital)
        self.series_id = series_id
        if not api_key:
            raise ValueError(f"[{name}] FRED API requires a valid api_key")
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://api.stlouisfed.org/fred/series/observations?series_id={self.series_id}&api_key={self.api_key}&file_type=json&sort_order=desc&limit=1"
        
        def fetch():
            with urllib.request.urlopen(url, timeout=5) as response:
                return json.loads(response.read().decode())
                
        data = await asyncio.to_thread(fetch)
        observations = data.get("observations", [])
        if not observations:
            raise ValueError(f"[{self.name}] No observation found on FRED")
            
        return {"value": float(observations[0]["value"])}
