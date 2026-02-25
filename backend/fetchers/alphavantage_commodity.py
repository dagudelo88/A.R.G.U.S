import asyncio
import json
import time
import urllib.request
from .base import BaseFetcher


class AlphaVantageCommodityFetcher(BaseFetcher):
    """Fetches physical commodity spot prices via AlphaVantage commodity endpoints.

    Supported commodity functions (AlphaVantage function names):
        WTI, BRENT, NATURAL_GAS, COPPER, ALUMINUM,
        WHEAT, CORN, COTTON, SUGAR, COFFEE

    Data is daily from AlphaVantage, so results are cached for 1 hour to avoid
    consuming rate-limited API calls on every pipeline tick.
    """

    BASE_URL = "https://www.alphavantage.co/query"
    # AlphaVantage commodity data refreshes daily; cache for 1 hour.
    CACHE_TTL_SECONDS = 3600

    # Class-level shared cache: {commodity_function: (fetched_at_ts, result_dict)}
    _cache: dict = {}

    def __init__(
        self,
        name: str,
        is_vital: bool,
        commodity_function: str,
        api_key: str,
    ):
        super().__init__(name, is_vital)
        self.commodity_function = commodity_function.upper()
        if not api_key:
            raise ValueError(
                f"[{name}] AlphaVantage requires a valid api_key"
            )
        self.api_key = api_key

    async def fetch_data(self) -> dict:
        now = time.time()
        cached = self.__class__._cache.get(self.commodity_function)
        if cached and (now - cached[0]) < self.CACHE_TTL_SECONDS:
            return cached[1]

        url = (
            f"{self.BASE_URL}"
            f"?function={self.commodity_function}"
            f"&interval=daily"
            f"&apikey={self.api_key}"
        )

        def fetch():
            with urllib.request.urlopen(url, timeout=10) as response:
                return json.loads(response.read().decode())

        data = await asyncio.to_thread(fetch)

        series = data.get("data", [])
        if len(series) < 2:
            return {"price": 0.0, "change": 0.0}

        latest_val = float(series[0].get("value") or 0)
        prev_val = float(series[1].get("value") or 0)

        change_pct = (
            ((latest_val - prev_val) / prev_val * 100) if prev_val else 0.0
        )

        result = {"price": latest_val, "change": change_pct}
        self.__class__._cache[self.commodity_function] = (now, result)
        return result
