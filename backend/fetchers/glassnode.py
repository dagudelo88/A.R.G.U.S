import asyncio
from .base import BaseFetcher

class GlassnodeFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, symbol: str, api_key: str):
        super().__init__(name, is_vital)
        self.symbol = symbol.upper()
        if not api_key:
            raise ValueError(f"[{name}] Glassnode API requires a valid api_key")
        self.api_key = api_key
        
    async def fetch_data(self) -> dict:
        # Placeholder struct until true endpoint logic is established
        await asyncio.sleep(0.3)
        return {
            "price": 50000.0,
            "change": 1.5
        }
