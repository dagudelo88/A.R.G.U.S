import asyncio
from .base import BaseFetcher

class ECBFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        # Mocking ECB data to avoid crashing the test connection
        await asyncio.sleep(0.3)
        return {
            "price": 1.10, # EUR/USD mock
            "change": 0.05
        }
