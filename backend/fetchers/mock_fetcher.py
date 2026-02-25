import asyncio
import random
from backend.fetchers.base import BaseFetcher

class MockFetcher(BaseFetcher):
    def __init__(self, name: str, is_vital: bool, fail_probability: float = 0.05):
        super().__init__(name, is_vital)
        self.fail_probability = fail_probability
        
        # We can simulate deliberate failure by checking for a sabotage file in the workspace
        import os
        self.sabotage_file = os.path.join(os.getcwd(), "SABOTAGE.txt")

    async def fetch_data(self) -> dict:
        import os
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.1, 0.4))
        
        # Manual sabotage trigger for testing the "skip on vital missing" rule
        if os.path.exists(self.sabotage_file) and self.is_vital:
            raise ConnectionError("Mock API failure (Sabotaged)")
            
        if random.random() < self.fail_probability:
            raise ConnectionError("Random Mock API failure")
            
        return {"value": random.random() * 100}
