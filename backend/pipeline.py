import asyncio
from datetime import datetime
import time
import os
import yaml
from backend.config_manager import load_settings
from backend.fetchers.mock_fetcher import MockFetcher
from backend.fetchers.binance import BinanceFetcher
from backend.fetchers.fred import FredFetcher
from backend.fetchers.finnhub import FinnhubFetcher
from backend.fetchers.coingecko import CoinGeckoFetcher
from backend.fetchers.coinmarketcap import CoinMarketCapFetcher
from backend.fetchers.sec_edgar import SecEdgarFetcher
from backend.fetchers.whalealert import WhaleAlertFetcher
from backend.fetchers.alphavantage import AlphaVantageFetcher
from backend.fetchers.alphavantage_commodity import AlphaVantageCommodityFetcher
from backend.fetchers.ecb import ECBFetcher
from backend.fetchers.glassnode import GlassnodeFetcher
from backend.fetchers.google_trends import GoogleTrendsFetcher
from backend.fetchers.sentiment import SentimentFetcher
from backend.storage_manager import StorageManager
from backend.tile_processor import process_fetcher_results_to_tiles, create_rgb_grid_from_tiles
import logging
import numpy as np

class Pipeline:
    def __init__(self, ws_manager=None):
        self.ws_manager = ws_manager
        self.settings = load_settings()
        self.interval = self.settings.interval_seconds
        self.vital_skip_enabled = self.settings.vital_skip_enabled
        self.max_failure_threshold_percent = self.settings.max_failure_threshold_percent
        self.running = False
        self.fetchers = []
        self.semantic_metrics = []  # Store semantic map for tile processing
        self.cycle_count = 0  # Track number of collection cycles

        self.storage = StorageManager(self.settings)

    def _load_semantic_map(self):
        map_path = self.settings.semantic_map_full_path
        if not os.path.exists(map_path):
            map_path = os.path.join(self.settings.project_root, "semantic_map.yaml.example")

        if os.path.exists(map_path):
            with open(map_path, "r") as f:
                smap = yaml.safe_load(f)
                self.semantic_metrics = smap.get("metrics", [])  # Store for tile processing
                metrics = self.semantic_metrics
                api_conns = self.settings.api_connections
                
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
                        if key:
                            self.fetchers.append(CoinGeckoFetcher(name, is_vital, coin_id, key))
                        else:
                            logging.warning(f"Skipping CoinGecko fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "COINMARKETCAP":
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("COINMARKETCAP", "")
                        if key:
                            self.fetchers.append(CoinMarketCapFetcher(name, is_vital, symbol, key))
                        else:
                            logging.warning(f"Skipping CoinMarketCap fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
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
                    elif source == "ALPHAVANTAGE_COMMODITY":
                        # Physical commodity spot prices (WTI, BRENT, COPPER, etc.)
                        # Reuses the ALPHAVANTAGE API key; responses are cached for 1 hour.
                        symbol = m.get("symbol", name.split("_")[0])
                        key = api_conns.get("ALPHAVANTAGE", "")
                        if key:
                            self.fetchers.append(AlphaVantageCommodityFetcher(name, is_vital, symbol, key))
                        else:
                            logging.warning(f"Skipping ALPHAVANTAGE_COMMODITY fetcher {name} due to missing API key")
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
                        if key:
                            self.fetchers.append(GoogleTrendsFetcher(name, is_vital, keyword, key))
                        else:
                            logging.warning(f"Skipping GOOGLE_TRENDS fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "SENTIMENT":
                        asset = m.get("asset", name.split("_")[0])
                        key = api_conns.get("SENTIMENT", "")
                        if key:
                            self.fetchers.append(SentimentFetcher(name, is_vital, asset, key))
                        else:
                            logging.warning(f"Skipping SENTIMENT fetcher {name} due to missing API key")
                            self.fetchers.append(MockFetcher(name, is_vital, 0.0))
                    else:
                        self.fetchers.append(MockFetcher(name, is_vital, fail_probability=0.0))
        else:
            self.fetchers.append(MockFetcher("btc_price_binance", True, 0.0))
            self.fetchers.append(MockFetcher("google_trends_bitcoin", False, 0.0))
            
    async def start(self):
        self.running = True

        # Reload settings and reinitialize fetchers when start is pushed
        self.settings = load_settings()
        self.fetchers = []
        self._load_semantic_map()
        
        # Validate that we have fetchers for all semantic metrics
        if len(self.fetchers) != len(self.semantic_metrics):
            logging.error(f"CRITICAL: Fetcher count ({len(self.fetchers)}) != semantic metrics count ({len(self.semantic_metrics)})")
            # Create mock fetchers for missing metrics
            existing_fetcher_names = {f.name for f in self.fetchers}
            for m in self.semantic_metrics:
                if m.get("name") not in existing_fetcher_names:
                    logging.warning(f"Adding mock fetcher for missing metric: {m.get('name')}")
                    self.fetchers.append(MockFetcher(m.get("name"), m.get("vital", False), 0.0))

        print(f"[{datetime.now()}] 🚀 A.R.G.U.S Pipeline Started")
        print(f"   Interval: {self.interval} seconds")
        print(f"   Targets: {len(self.fetchers)} API fetchers")
        print(f"   Vital Skip Enabled: {self.vital_skip_enabled}")
        print(f"   Max Failure Threshold: {self.max_failure_threshold_percent}%")
        print(f"   Storage Path: {self.storage.settings.argus_root}")
        print("=" * 60)

        while self.running:
            # Re-load config settings exactly on clock tick
            old_interval = self.interval
            self.settings = load_settings()
            self.interval = self.settings.interval_seconds
            self.vital_skip_enabled = self.settings.vital_skip_enabled
            self.max_failure_threshold_percent = self.settings.max_failure_threshold_percent

            if old_interval != self.interval:
                print(f"   🔄 Interval updated: {old_interval}s → {self.interval}s")

            start_time = time.time()
            snapshot_utc_ns = int(time.time() * 1e9)

            self.cycle_count += 1
            cycle_start = datetime.now()
            print(f"\n[{cycle_start}] 📊 Starting Collection Cycle #{self.cycle_count}")
            print(f"   Timestamp: {cycle_start.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   UTC Nanoseconds: {snapshot_utc_ns}")
            print(f"   WebSocket manager available: {self.ws_manager is not None}")
            
            # Run all fetchers concurrently with a semaphore
            sem = asyncio.Semaphore(10)
            async def fetch_with_sem(f):
                async with sem:
                    return await f.get_value()
            
            results = await asyncio.gather(*(fetch_with_sem(f) for f in self.fetchers))

            # Process fetcher results into tiles (same as API testing)
            try:
                tiles = process_fetcher_results_to_tiles(self.fetchers, results, self.semantic_metrics)

                if len(tiles) != len(self.semantic_metrics):
                    logging.error(f"CRITICAL: Generated {len(tiles)} tiles but expected {len(self.semantic_metrics)}")

            except Exception as e:
                logging.error(f"CRITICAL: Failed to process tiles: {e}")
                # Create error tiles for all positions
                tiles = []
                for m in self.semantic_metrics:
                    tiles.append({
                        "label": f"{m.get('name')}: TILE_PROCESSING_ERROR",
                        "region": m.get('region', [0, 0, 0, 0]),
                        "color": "#ff0000",
                        "trend": "stable"
                    })

            # Count vital failures and calculate failure rate
            vital_failed = False
            failed_metrics = []
            success_count = 0
            error_count = 0

            for tile in tiles:
                if "#ff" in tile.get("color", ""):  # Red colors indicate errors
                    error_count += 1
                    if "[VITAL]" in tile.get("label", ""):
                        vital_failed = True
                        # Extract metric name from label
                        metric_name = tile.get("label", "").split(":")[0].replace(" [VITAL]", "")
                        failed_metrics.append(metric_name)
                else:
                    success_count += 1

            # Calculate true failure rate (excluding cached data)
            total_tiles = len(tiles)
            cached_count = sum(1 for tile in tiles if "CACHE" in tile.get("label", "") or "cached" in tile.get("label", "").lower())
            true_error_count = error_count - cached_count
            true_failure_rate_percent = (true_error_count / total_tiles) * 100 if total_tiles > 0 else 100.0
            failure_threshold_exceeded = true_failure_rate_percent > self.max_failure_threshold_percent

            # Log detailed collection results
            elapsed = time.time() - start_time
            # Count cached vs failed
            cached_count = sum(1 for tile in tiles if "CACHE" in tile.get("label", "") or "cached" in tile.get("label", "").lower())
            true_error_count = error_count - cached_count

            print(f"   ✅ Fetched {len(results)} results from {len(self.fetchers)} APIs in {elapsed:.2f}s")
            print(f"   📊 Generated {total_tiles} tiles ({success_count} fresh, {cached_count} cached, {true_error_count} failed)")
            print(f"   📈 True Failure Rate: {(true_error_count/total_tiles)*100:.1f}% (threshold: {self.max_failure_threshold_percent:.1f}%)")

            if vital_failed:
                print(f"   🚨 Vital APIs failed: {', '.join(failed_metrics)}")

            if failure_threshold_exceeded:
                print(f"   🚫 Failure threshold exceeded - snapshot will be skipped")

            # Data block to emit/store - include tile data for real-time visualization
            grid_data = {
                "timestamp": str(datetime.now()),
                "snapshot_utc_ns": snapshot_utc_ns,
                "total_tiles": len(tiles),
                "successful_tiles": success_count,
                "cached_tiles": cached_count,
                "error_tiles": true_error_count,
                "failure_rate_percent": true_failure_rate_percent,
                "failure_threshold_percent": self.max_failure_threshold_percent,
                "tiles": tiles,  # Include tile data for real-time visualization
            }

            # Check failure rate threshold first
            if failure_threshold_exceeded:
                print(f"   🚨 Snapshot SKIPPED! True failure rate {true_failure_rate_percent:.1f}% exceeds threshold {self.max_failure_threshold_percent:.1f}%")
                print(f"[{datetime.now()}] ❌ Collection cycle #{self.cycle_count} skipped due to quality threshold")
                grid_data["status"] = "SKIPPED"
                grid_data["error"] = f"True failure rate {true_failure_rate_percent:.1f}% exceeds threshold {self.max_failure_threshold_percent:.1f}%"
                grid_data["skip_reason"] = "failure_rate_threshold_exceeded"
                # Do NOT trigger storage write.

            elif vital_failed and self.vital_skip_enabled:
                print(f"   🚨 Snapshot SKIPPED! Vital APIs offline: {failed_metrics}")
                print(f"[{datetime.now()}] ❌ Collection cycle #{self.cycle_count} skipped due to vital API failures")
                grid_data["status"] = "SKIPPED"
                grid_data["error"] = f"Collection paused - vital data source unavailable: {', '.join(failed_metrics)}. System maintains data quality by skipping collections when critical APIs fail. Grid shows last successful data."
                grid_data["failed_metrics"] = failed_metrics
                grid_data["skip_reason"] = "vital_apis_failed"
                # Do NOT trigger storage write.

            else:
                grid_data["status"] = "ACTIVE"

                # Generate real RGB grid from tiles (not mock!)
                try:
                    real_grid_rgb = create_rgb_grid_from_tiles(tiles, (500, 500))

                    # Validate grid
                    if real_grid_rgb.shape != (500, 500, 3):
                        raise ValueError(f"Invalid grid shape: {real_grid_rgb.shape}")

                    # Save via Storage Manager with comprehensive data
                    snapshot_metadata = {
                        "total_tiles": len(tiles),
                        "successful_tiles": success_count,
                        "error_tiles": true_error_count,
                        "failure_rate_percent": true_failure_rate_percent,
                        "failure_threshold_percent": self.max_failure_threshold_percent,
                        "vital_failed": vital_failed,
                        "fetcher_count": len(self.fetchers),
                        "collection_duration_seconds": elapsed,
                        "timestamp_utc": str(datetime.now()),
                    }

                    self.storage.save_snapshot(
                        real_grid_rgb,
                        snapshot_utc_ns,
                        raw_metrics=tiles,  # Processed tiles for ML
                        fetcher_results=results,  # Raw fetcher responses
                        metadata=snapshot_metadata
                    )

                    grid_data["saved_to"] = "HDF5 & WebP"
                    grid_data["grid_generated"] = "REAL_SEMANTIC"
                    grid_data["raw_data_stored"] = "YES"

                    print(f"   💾 Saved snapshot #{self.cycle_count} to HDF5 & WebP")
                    print(f"[{datetime.now()}] ✅ Collection cycle #{self.cycle_count} completed successfully")
                    print(f"   Status: ACTIVE | Tiles: {success_count}/{len(tiles)} | Quality: {failure_rate_percent:.1f}% failures")

                except Exception as e:
                    logging.error(f"Grid generation/storage failed: {e}")
                    print(f"[{datetime.now()}] ❌ Error generating/saving grid: {e}")
                    grid_data["error"] = f"Grid generation failed: {str(e)}"
                    grid_data["status"] = "ERROR"
            
            if self.ws_manager:
                print(f"   📡 Broadcasting to WebSocket: status={grid_data.get('status')}, tiles={len(grid_data.get('tiles', []))}")
                await self.ws_manager.broadcast(grid_data)
                active_clients = len(getattr(self.ws_manager, 'active_connections', []))
                print(f"   📡 Broadcasted {len(grid_data.get('tiles', []))} tiles to {active_clients} connected clients")
                
            elapsed = time.time() - start_time
            sleep_time = max(0, self.interval - elapsed)
            if sleep_time > 0:
                print(f"   ⏱️  Cycle completed in {elapsed:.2f}s, sleeping for {sleep_time:.2f}s ({self.interval}s interval)")
                print("-" * 60)
                await asyncio.sleep(sleep_time)
            else:
                print(f"   ⚠️  Cycle took {elapsed:.2f}s (longer than {self.interval}s interval), starting next cycle immediately")
                print("-" * 60)
            
    def stop(self):
        self.running = False
        print(f"\n[{datetime.now()}] 🛑 A.R.G.U.S Pipeline Stopped")
        print("=" * 60)
