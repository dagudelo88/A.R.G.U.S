import asyncio
import aiohttp
from .base import BaseFetcher
import logging

class ECBFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        # The ECB API requires no auth key, so we ignore api_key
        
    async def fetch_data(self) -> dict:
        url = f"https://data-api.ecb.europa.eu/service/data/EXR/D.{self.symbol}.EUR.SP00.A"
        params = {
            "format": "csvdata",
            "detail": "dataonly",
            "lastNObservations": "2"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as resp:
                resp.raise_for_status()
                text = await resp.text()

        lines = text.strip().split('\n')
        data_lines = [line for line in lines if line.startswith('EXR.')]
        
        if len(data_lines) == 0:
            raise ValueError(f"No valid observations returned for {self.symbol}/EUR")
            
        current_val = float(data_lines[0].split(',')[-1].strip())
        change_pct = 0.0
        
        if len(data_lines) > 1:
            prev_val = float(data_lines[1].split(',')[-1].strip())
            if prev_val > 0:
                change_pct = ((current_val - prev_val) / prev_val) * 100.0
                
        return {
            "price": current_val,
            "change": round(change_pct, 4)
        }
