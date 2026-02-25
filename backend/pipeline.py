import asyncio
from datetime import datetime
import time
import os
import yaml
from backend.config_manager import load_config
from backend.fetchers.mock_fetcher import MockFetcher
from backend.fetchers.binance import BinanceFetcher
from backend.fetchers.fred import FredFetcher
from backend.fetchers.finnhub import FinnhubFetcher
from backend.fetchers.coingecko import CoinGeckoFetcher
from backend.fetchers.coinmarketcap import CoinMarketCapFetcher
from backend.fetchers.sec_edgar import SecEdgarFetcher
from backend.fetchers.whalealert import WhaleAlertFetcher
from backend.fetchers.alphavantage import AlphaVantageFetcher
from backend.fetchers.ecb import ECBFetcher
from backend.fetchers.glassnode import GlassnodeFetcher
from backend.fetchers.google_trends import GoogleTrendsFetcher
from backend.fetchers.sentiment import SentimentFetcher
from backend.storage_manager import StorageManager
import logging
import numpy as np

class Pipeline:
    def __init__(self, ws_manager=None):
        self.ws_manager = ws_manager
        self.config = load_config()
        self.interval = self.config.get("interval_seconds", 10)
        self.vital_skip_enabled = self.config.get("vital_skip_enabled", True)
        self.running = False
        self.fetchers = []
        
        argus_root = self.config.get("argus_root", os.getcwd())
        timezone = self.config.get("preferred_timezone", "America/Bogota")
        self.storage = StorageManager(argus_root, timezone)

    def _load_semantic_map(self):
        map_path = os.path.join(os.getcwd(), "semantic_map.yaml")
        if not os.path.exists(map_path):
            map_path = os.path.join(os.getcwd(), "semantic_map.yaml.example")
            
        if os.path.exists(map_path):
            with open(map_path, "r") as f:
                smap = yaml.safe_load(f)
                metrics = smap.get("metrics", [])
                api_conns = self.config.get("api_connections", {})
                
                for m in metrics:
                    name = m.get("name")
                    is_vital = m.get("vital", False)
                    source = m.get("source", "").upper()
                    
                    if source == "BINANCE":
                        symbol = m.get("symbol", name)
                        key = api_conns.get("BINANCE", "")
                        self.fetchers.append(BinanceFetcher(name, is_vital, symbol, key))
                    elif source == "FRED":
                        series_id = m.get("series_id", name)
                        key = api_conns.get("FRED", "")
                        if key:
                            self.fetchers.append(FredFetcher(name, is_vital, series_id, key))
                        else:
                            logging.warning(f"Skipping FRED fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "FINNHUB":
                        symbol = m.get("symbol", name)
                        key = api_conns.get("FINNHUB", "")
                        if key:
                            self.fetchers.append(FinnhubFetcher(name, is_vital, symbol, key))
                        else:
                            logging.warning(f"Skipping FINNHUB fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "COINGECKO":
                        coin_id = m.get("coin_id", name.split("_")[0]) # Extract if not specified
                        key = api_conns.get("COINGECKO", "")
                        self.fetchers.append(CoinGeckoFetcher(name, is_vital, coin_id, key))
                    elif source == "COINMARKETCAP":
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("COINMARKETCAP", "")
                        self.fetchers.append(CoinMarketCapFetcher(name, is_vital, symbol, key))
                    elif source == "WHALEALERT":
                        key = api_conns.get("WHALEALERT", "")
                        if key:
                            self.fetchers.append(WhaleAlertFetcher(name, is_vital, key))
                        else:
                            logging.warning(f"Skipping WhaleAlert fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "SEC_EDGAR":
                        cik = m.get("cik", "0000320193") # Default to Apple if not specified
                        key = api_conns.get("SEC_EDGAR", "argus_system@example.com")
                        self.fetchers.append(SecEdgarFetcher(name, is_vital, target=cik, email=key))
                    elif source == "ALPHAVANTAGE":
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("ALPHAVANTAGE", "")
                        if key:
                            self.fetchers.append(AlphaVantageFetcher(name, is_vital, symbol, key))
                        else:
                            logging.warning(f"Skipping ALPHAVANTAGE fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "ECB":
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("ECB", "")
                        self.fetchers.append(ECBFetcher(name, is_vital, symbol, key))
                    elif source == "GLASSNODE":
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("GLASSNODE", "")
                        if key:
                            self.fetchers.append(GlassnodeFetcher(name, is_vital, symbol, key))
                        else:
                            logging.warning(f"Skipping GLASSNODE fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "GOOGLE_TRENDS":
                        keyword = m.get("keyword", name.split("_")[0])
                        key = api_conns.get("GOOGLE_TRENDS", "")
                        self.fetchers.append(GoogleTrendsFetcher(name, is_vital, keyword, key))
                    elif source == "SENTIMENT":
                        asset = m.get("asset", name.split("_")[0])
                        key = api_conns.get("SENTIMENT", "")
                        self.fetchers.append(SentimentFetcher(name, is_vital, asset, key))
                    else:
                        self.fetchers.append(MockFetcher(name, is_vital, fail_probability=0.0))
        else:
            self.fetchers.append(MockFetcher("btc_price_binance", True, 0.0))
            self.fetchers.append(MockFetcher("google_trends_bitcoin", False, 0.0))
            
    async def start(self):
        self.running = True
        
        # Hydrate configuration and map fetchers EXACTLY when start is pushed
        self.config = load_config()
        self.fetchers = []
        self._load_semantic_map()
        
        print(f"[{datetime.now()}] A.R.G.U.S Pipeline Started (Interval: {self.interval}s, Targets: {len(self.fetchers)})")
        
        while self.running:
            # Re-load config settings exactly on clock tick
            self.config = load_config()
            self.interval = self.config.get("interval_seconds", 10)
            self.vital_skip_enabled = self.config.get("vital_skip_enabled", True)
            
            start_time = time.time()
            snapshot_utc_ns = int(time.time() * 1e9)
            
            # Run all fetchers concurrently with a semaphore
            sem = asyncio.Semaphore(10)
            async def fetch_with_sem(f):
                async with sem:
                    return await f.get_value()
            
            results = await asyncio.gather(*(fetch_with_sem(f) for f in self.fetchers))
            
            vital_failed = False
            failed_metrics = []
            
            # Check results
            for f, res in zip(self.fetchers, results):
                if res["status"] == "vital_failed":
                    vital_failed = True
                    failed_metrics.append(f.name)
            
            # Data block to emit/store
            grid_mock_data = {
                "timestamp": str(datetime.now()),
                "snapshot_utc_ns": snapshot_utc_ns,
            }
            
            if vital_failed and self.vital_skip_enabled:
                print(f"🚨 Snapshot SKIPPED! Vital API offline: {failed_metrics}")
                grid_mock_data["status"] = "SKIPPED"
                grid_mock_data["error"] = f"Vital metrics missing: {', '.join(failed_metrics)}"
                grid_mock_data["failed_metrics"] = failed_metrics
                # Do NOT trigger storage write.
            else:
                grid_mock_data["status"] = "ACTIVE"
                # Generate a mock 500x500 RGB uint8 grid
                # In production, this would be computed using the results dict and semantic map
                mock_grid_rgb = np.random.randint(0, 255, (500, 500, 3), dtype=np.uint8)
                
                # Save via Storage Manager
                try:
                    self.storage.save_snapshot(mock_grid_rgb, snapshot_utc_ns)
                    grid_mock_data["saved_to"] = "HDF5 & WebP"
                except Exception as e:
                    print(f"[{datetime.now()}] ❌ Error saving snapshot: {e}")
            
            if self.ws_manager:
                await self.ws_manager.broadcast(grid_mock_data)
                
            elapsed = time.time() - start_time
            sleep_time = max(0, self.interval - elapsed)
            await asyncio.sleep(sleep_time)
            
    def stop(self):
        self.running = False
        print(f"[{datetime.now()}] A.R.G.U.S Pipeline Stopped")
