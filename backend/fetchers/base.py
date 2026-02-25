import asyncio
from abc import ABC, abstractmethod
import time
import logging

class BaseFetcher(ABC):
    def __init__(self, name: str, is_vital: bool):
        self.name = name
        self.is_vital = is_vital
        self.last_known_value = None

    @abstractmethod
    async def fetch_data(self) -> dict:
        """Fetch metric data. Returns a dict of values."""
        pass

    async def get_value(self) -> dict:
        retries = 3
        delay = 1.0
        
        last_err = "Unknown timeout"
        for attempt in range(retries):
            try:
                # 20 second timeout per fetch to allow heavy operations like edgartools XML parsing or Scrape.do headless browser rendering
                data = await asyncio.wait_for(self.fetch_data(), timeout=20.0)
                self.last_known_value = data
                return {"status": "success", "data": data, "vital": self.is_vital}
            except Exception as e:
                last_err = str(e) or type(e).__name__
                logging.warning(f"[{self.name}] Fetch error (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(delay)
                    delay *= 2
        
        # If we reach here, we failed 3 times
        if self.is_vital:
            return {
                "status": "vital_failed", 
                "error": f"Vital fetcher {self.name} failed after {retries} retries. (Last err: {last_err})"
            }
        else:
            return {
                "status": "cached", 
                "data": self.last_known_value, 
                "vital": self.is_vital,
                "error": f"Using cached data (Last err: {last_err})"
            }
