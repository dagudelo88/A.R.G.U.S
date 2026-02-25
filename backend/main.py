import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import time

import os
from pydantic import BaseModel
from backend.config_manager import load_settings, save_config, Settings

app = FastAPI(title="A.R.G.U.S API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from typing import Dict, Optional

class ConfigModel(BaseModel):
    argus_root: str
    api_connections: Optional[Dict[str, str]] = {}
    interval_seconds: int = 60
    max_runtime_hours: int = 0
    preferred_timezone: str = "America/Bogota"
    vital_skip_enabled: bool = True
    max_failure_threshold_percent: float = 10.0

@app.get("/api/config")
def get_config():
    settings = load_settings()
    return {
        "argus_root": settings.argus_root,
        "api_connections": settings.api_connections,
        "interval_seconds": settings.interval_seconds,
        "max_runtime_hours": settings.max_runtime_hours,
        "preferred_timezone": settings.preferred_timezone,
        "vital_skip_enabled": settings.vital_skip_enabled,
        "max_failure_threshold_percent": settings.max_failure_threshold_percent,
    }

@app.post("/api/config")
def update_config(config: ConfigModel):
    save_config({
        "argus_root": config.argus_root,
        "api_connections": config.api_connections,
        "interval_seconds": config.interval_seconds,
        "max_runtime_hours": config.max_runtime_hours,
        "preferred_timezone": config.preferred_timezone,
        "vital_skip_enabled": config.vital_skip_enabled,
        "max_failure_threshold_percent": config.max_failure_threshold_percent,
    })
    return {"status": "success"}

class ConnectionTestModel(BaseModel):
    source: str
    api_key: str
    allow_mock: bool = False

import yaml
from backend.tile_processor import process_fetcher_results_to_tiles

@app.post("/api/connections/test")
async def test_api_connection(data: ConnectionTestModel):
    source = data.source.upper()
    key = data.api_key
    allow_mock = data.allow_mock
    
    if not allow_mock and not key and source not in ["BINANCE", "ECB"]:
        return {"status": "error", "error": "API Key is empty"}
        
    try:
        # 1. Base API Key String check constraints
        key_valid = False
        if source in ["BINANCE", "ECB"]: key_valid = True
        elif source == "FRED" and len(key) == 32: key_valid = True
        elif source == "FINNHUB" and len(key) > 5: key_valid = True
        elif source == "COINGECKO" and len(key) >= 20: key_valid = True
        elif source == "WHALEALERT" and len(key) > 5: key_valid = True
        elif source == "SEC_EDGAR" and "@" in key and "." in key: key_valid = True
        elif source in ["COINMARKETCAP", "GLASSNODE", "ALPHAVANTAGE", "ALPHAVANTAGE_COMMODITY", "GOOGLE_TRENDS", "SENTIMENT"] and len(key) > 3: key_valid = True
        
        if not key_valid and not allow_mock:
             return {"status": "error", "error": f"Invalid Key format for {source}"}
            
        # 2. Extract matched metrics from the Semantic layout
        map_path = os.path.join(os.getcwd(), "semantic_map.yaml")
        if not os.path.exists(map_path):
            map_path = os.path.join(os.getcwd(), "semantic_map.yaml.example")
            
        mapped_metrics = []
        if os.path.exists(map_path):
            with open(map_path, "r") as f:
                smap = yaml.safe_load(f)
                all_metrics = smap.get("metrics", [])
                
                # Filter metrics assigned ONLY to this tested API source
                source_metrics = [m for m in all_metrics if m.get("source", "").upper() == source]
                
                from backend.fetchers.binance import BinanceFetcher
                from backend.fetchers.fred import FredFetcher
                from backend.fetchers.finnhub import FinnhubFetcher
                from backend.fetchers.coingecko import CoinGeckoFetcher
                from backend.fetchers.coinmarketcap import CoinMarketCapFetcher
                from backend.fetchers.sec_edgar import SecEdgarFetcher
                from backend.fetchers.whalealert import WhaleAlertFetcher
                from backend.fetchers.mock_fetcher import MockFetcher
                from backend.fetchers.google_trends import GoogleTrendsFetcher
                from backend.fetchers.sentiment import SentimentFetcher
                from backend.fetchers.alphavantage import AlphaVantageFetcher
                from backend.fetchers.alphavantage_commodity import AlphaVantageCommodityFetcher
                from backend.fetchers.ecb import ECBFetcher
                from backend.fetchers.glassnode import GlassnodeFetcher
                
                # Fetch all mapped metrics to construct a complete grid heat-map
                test_metrics = source_metrics
                fetchers = []
                metric_to_fetcher_idx = {}  # Track which metric corresponds to which fetcher

                for idx, m in enumerate(test_metrics):
                    name = m.get("name", "unknown")
                    is_vital = m.get("vital", False)
                    parts = name.split("_")
                    metric_to_fetcher_idx[name] = idx

                    if not key_valid:
                        fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "BINANCE":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "BTCUSDT")
                        fetchers.append(BinanceFetcher(name, is_vital, symbol, key))
                    elif source == "FRED":
                        series = m.get("series_id", parts[1] if len(parts) > 1 else "GDP")
                        fetchers.append(FredFetcher(name, is_vital, series, key))
                    elif source == "FINNHUB":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "AAPL")
                        if key_valid:
                            fetchers.append(FinnhubFetcher(name, is_vital, symbol, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "COINGECKO":
                        coin_id = m.get("coin_id", parts[1] if len(parts) > 1 else "bitcoin")
                        if key_valid:
                            fetchers.append(CoinGeckoFetcher(name, is_vital, coin_id, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "COINMARKETCAP":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "BTC")
                        if key_valid:
                            fetchers.append(CoinMarketCapFetcher(name, is_vital, symbol, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "WHALEALERT":
                        # WhaleAlert __init__ raises on empty key — must guard.
                        if key_valid:
                            fetchers.append(WhaleAlertFetcher(name, is_vital, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "SEC_EDGAR":
                        cik = m.get("cik", "0000320193")
                        # We use the API Key input field in the UI to capture the User Agent Email required by the SEC
                        fetchers.append(SecEdgarFetcher(name, is_vital, target=cik, email=key))
                    elif source == "GOOGLE_TRENDS":
                        keyword = m.get("keyword", parts[1] if len(parts) > 1 else "bitcoin")
                        if key_valid:
                            fetchers.append(GoogleTrendsFetcher(name, is_vital, keyword, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "SENTIMENT":
                        asset = m.get("asset", parts[1] if len(parts) > 1 else "BTC")
                        if key_valid:
                            fetchers.append(SentimentFetcher(name, is_vital, asset, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "ALPHAVANTAGE":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "SPY")
                        if key_valid:
                            fetchers.append(AlphaVantageFetcher(name, is_vital, symbol, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "ALPHAVANTAGE_COMMODITY":
                        # Physical commodity spot prices — reuses the ALPHAVANTAGE key.
                        symbol = m.get("symbol", parts[2] if len(parts) > 2 else "WTI")
                        av_key = key if key_valid else ""
                        if av_key:
                            fetchers.append(AlphaVantageCommodityFetcher(name, is_vital, symbol, av_key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    elif source == "ECB":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "USD")
                        fetchers.append(ECBFetcher(name, is_vital, symbol, key))
                    elif source == "GLASSNODE":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "BTC")
                        if key_valid:
                            fetchers.append(GlassnodeFetcher(name, is_vital, symbol, key))
                        else:
                            fetchers.append(MockFetcher(name, is_vital, 0.0))
                    else:
                        fetchers.append(MockFetcher(name, is_vital, 0.0))
                
                import asyncio
                sem = asyncio.Semaphore(10)
                async def fetch_with_sem(f):
                    async with sem:
                        return await f.get_value()

                results = await asyncio.gather(*(fetch_with_sem(f) for f in fetchers))

                # Process results and ensure ALL metrics get tiles (even failed ones)
                fetcher_results = {}
                for m, res in zip(test_metrics, results):
                    name = m.get("name")
                    fetcher_results[name] = res

                # Generate tiles for ALL metrics in the semantic map for this source
                for m in test_metrics:
                    name = m.get("name")
                    vital = " [VITAL]" if m.get("vital") else ""
                    coords = m.get('region', [0,0,0,0])
                    metric_index = list(all_metrics).index(m) if m in all_metrics else "unknown"

                    # Get result for this metric, or create error if no fetcher was created
                    res = fetcher_results.get(name)
                    if not res:
                        # This should not happen with current logic, but handle it
                        error_msg = f"CRITICAL: No fetcher created for {source} metric {name} at index {metric_index}"
                        print(error_msg)
                        res = {"status": "error", "error": error_msg}

                    val_str = "Error/Offline"
                    hex_color = "#333333"
                    trend = "stable"

                    if res.get("status") == "success":
                        data = res.get("data", {})
                        if isinstance(data, dict):
                            price = data.get("price", 0.0)
                            change = data.get("change", 0.0)

                            if change > 0: trend = "up"
                            elif change < 0: trend = "down"

                            safe_val = price if price != 0.0 else float(data.get("value", 0.0))

                            if price:
                                val_str = f"${price:,.2f}"
                                if change:
                                    val_str += f" ({change:+.2f}%)"
                            else:
                                val_str = str(data.get("value", "OK"))

                            import math
                            # 3-Channel Thermal Encoding for Vision Transformer Data
                            # [R] Channel: Escalates from 0 to 255 based on Negative % Trends (Max at -10%)
                            # [G] Channel: Escalates from 0 to 255 based on Positive % Trends (Max at +10%)
                            # [B] Channel: Logarithmic Baseline Magnitude (Log10 scale isolating relative asset weight)
                            c_map = max(-10.0, min(10.0, float(change)))

                            r_val = 0
                            g_val = 0

                            if c_map < 0:
                                r_val = int((abs(c_map) / 10.0) * 200) + 55
                            elif c_map > 0:
                                g_val = int((c_map / 10.0) * 200) + 55

                            # Log base 10 algorithm compressing multi-million assets cleanly to 0-255 bounds
                            safe_magnitude = max(0.0, float(safe_val))
                            b_val = min(255, max(30, int(math.log10(safe_magnitude + 1) * 35)))

                            if change == 0.0 and price == 0.0 and safe_val > 0:
                                # Data structures with ONLY absolute value (like FRED/On-Chain) -> draw purples/blues
                                r_val = int((math.log10(safe_magnitude + 1) / 10.0) * 200) + 50

                            hex_color = f"#{r_val:02x}{g_val:02x}{b_val:02x}"
                        else:
                            val_str = "Data OK"
                            hex_color = "#00ff41"
                    else:
                        # Create detailed error message with API, index, and expected metric
                        error_type = res.get("status", "unknown")
                        error_msg = res.get("error", "Unknown error")
                        metric_index = test_metrics.index(m) if m in test_metrics else "unknown"

                        val_str = f"[{source}] ERROR: {error_msg[:50]}"
                        hex_color = "#ff0000"  # Bright red for errors

                        # Log detailed error information
                        print(f"API ERROR - Source: {source}, Index: {metric_index}, Metric: {name}, Status: {error_type}, Error: {error_msg}")

                    metric_payload = {
                        "label": f"{name}{vital}: {val_str}",
                        "region": coords,
                        "color": hex_color,
                        "trend": trend
                    }

                    if res.get("status") == "success" and isinstance(res.get("data", {}), dict) and "open" in res.get("data", {}):
                        metric_payload["ohlc"] = {
                            "open": res.get("data").get("open", 0.0),
                            "high": res.get("data").get("high", 0.0),
                            "low": res.get("data").get("low", 0.0),
                            "close": res.get("data").get("close", res.get("data").get("price", 0.0))
                        }

                    mapped_metrics.append(metric_payload)

        # Final verification: ensure all source metrics have tiles
        processed_metric_names = {m.get("name") for m in test_metrics}
        if len(mapped_metrics) != len(test_metrics):
            missing_count = len(test_metrics) - len(mapped_metrics)
            print(f"WARNING: {missing_count} metrics for {source} were not processed!")
            # Add error tiles for any missing metrics
            for m in test_metrics:
                metric_name = m.get("name")
                if metric_name not in processed_metric_names:
                    error_payload = {
                        "label": f"{metric_name}: CRITICAL ERROR - Metric not processed",
                        "region": m.get('region', [0,0,0,0]),
                        "color": "#ff0000",
                        "trend": "stable"
                    }
                    mapped_metrics.append(error_payload)
                    print(f"Added error tile for unprocessed metric: {metric_name}")

        # Count successful vs error tiles
        error_count = sum(1 for m in mapped_metrics if "#ff" in m.get("color", ""))
        success_count = len(mapped_metrics) - error_count

        if error_count > 0:
            status_msg = f"Partial Success ({success_count} OK, {error_count} errors)"
        else:
            status_msg = f"Operational ({len(mapped_metrics)} targets mapped)"

        if len(mapped_metrics) == 0:
            status_msg = f"Valid Key (0 matching metrics mapped)"

        return {
            "status": "success", 
            "message": status_msg,
            "metrics": mapped_metrics # Pass back to Frontend
        }
            
    except Exception as e:
        # Even on a hard crash, generate visible error tiles for every position in
        # this source so the frontend never silently drops a region.
        crash_tiles: list = []
        try:
            map_path_fb = os.path.join(os.getcwd(), "semantic_map.yaml")
            if os.path.exists(map_path_fb):
                with open(map_path_fb) as _fb:
                    _fb_smap = yaml.safe_load(_fb)
                    for tile_idx, m in enumerate(_fb_smap.get("metrics", [])):
                        if m.get("source", "").upper() == source:
                            crash_tiles.append({
                                "label": f"[{tile_idx}] {source}: CRASH — {str(e)[:50]}",
                                "region": m.get("region", [0, 0, 0, 0]),
                                "color": "#ff0000",
                                "trend": "stable",
                            })
        except Exception:
            pass
        if crash_tiles:
            return {"status": "success", "message": f"CRASH: {str(e)}", "metrics": crash_tiles}
        return {"status": "error", "error": str(e)}

@app.get("/api/test-config")
async def get_test_config():
    settings = load_settings()
    api_conns = settings.api_connections

    # Load the full semantic map once so we can generate fallback error tiles for
    # any source whose test completely fails (no silent failures).
    map_path = settings.semantic_map_full_path
    all_map_metrics: list = []
    if os.path.exists(map_path):
        with open(map_path) as _f:
            _smap = yaml.safe_load(_f)
            all_map_metrics = _smap.get("metrics", [])

    # All tracked sources — ALPHAVANTAGE_COMMODITY reuses the ALPHAVANTAGE key.
    sources = [
        "BINANCE", "FRED", "FINNHUB", "COINGECKO", "COINMARKETCAP",
        "WHALEALERT", "SEC_EDGAR", "ALPHAVANTAGE", "ALPHAVANTAGE_COMMODITY",
        "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT",
    ]

    tasks = []
    for source in sources:
        key = (
            api_conns.get(source, "") or api_conns.get("ALPHAVANTAGE", "")
            if source == "ALPHAVANTAGE_COMMODITY"
            else api_conns.get(source, "")
        )
        if not key and source == "SEC_EDGAR":
            key = "argus_system@example.com"
        req = ConnectionTestModel(source=source, api_key=key, allow_mock=True)
        tasks.append(test_api_connection(req))

    raw_results = await asyncio.gather(*tasks)

    # Build keyed result dict. For any source that fails completely, generate
    # visible red error tiles (with tile index) so no tile is ever invisible.
    results_by_source: dict = {}
    total = 0
    for source, res in zip(sources, raw_results):
        if isinstance(res, dict) and res.get("status") == "success":
            results_by_source[source] = res
            total += len(res.get("metrics", []))
        else:
            error_msg = (
                res.get("error", "Test failed") if isinstance(res, dict) else str(res)
            )
            # Generate one visible error tile per position belonging to this source.
            error_tiles = [
                {
                    "label": f"[{tile_idx}] {source}: {error_msg[:60]}",
                    "region": m.get("region", [0, 0, 0, 0]),
                    "color": "#ff3333",   # bright red — clearly an error, never invisible
                    "trend": "stable",
                }
                for tile_idx, m in enumerate(all_map_metrics)
                if m.get("source", "").upper() == source
            ]
            results_by_source[source] = {
                "status": "success",   # treated as success so frontend renders the tiles
                "metrics": error_tiles,
                "message": f"ERROR: {error_msg}",
            }
            total += len(error_tiles)

    return {
        "status": "success",
        "message": f"Operational ({total} / 400 targets mapped)",
        "results": results_by_source,
    }

@app.get("/api/browse")
def browse_directory(path: str = ""):
    if not path or path == "~":
        path = os.path.expanduser("~")
    
    # If explicitly asking for drives on Windows
    if path == "DRIVES" and os.name == "nt":
        import string
        drives = [f"{d}:\\" for d in string.ascii_uppercase if os.path.exists(f"{d}:\\")]
        return {"current_path": "DRIVES", "parent_path": "", "directories": drives}
    
    # Check if we should fallback from a bogus path
    if path == "DRIVES" and os.name != "nt":
        path = "/"
        
    # ensure it's absolute
    path = os.path.abspath(path)
    
    if not os.path.exists(path) or not os.path.isdir(path):
        return {"current_path": path, "directories": [], "error": "Invalid path"}
    
    try:
        items = os.listdir(path)
        directories = [d for d in items if os.path.isdir(os.path.join(path, d)) and not d.startswith('.')]
        directories.sort()
        parent = os.path.abspath(os.path.join(path, os.pardir))
        
        # If we reached the root of a drive on Windows, the parent is "DRIVES" 
        if parent == path and os.name == "nt":
            parent = "DRIVES"
        # On Linux/str, root parent is empty to disable going higher
        elif parent == path:
            parent = ""
            
        return {"current_path": path, "parent_path": parent, "directories": directories}
    except Exception as e:
        return {"current_path": path, "directories": [], "error": str(e)}


from fastapi import WebSocketDisconnect
from typing import List
from backend.pipeline import Pipeline

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        # Create a copy of the list to avoid modifying during iteration
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)

manager = ConnectionManager()
pipeline = Pipeline(ws_manager=manager)

@app.on_event("startup")
async def startup_event():
    # Pipeline is no longer auto-started to prevent Free-Tier API limit bans.
    # It must be explicitly triggered by the user via the frontend.
    pass

@app.post("/api/pipeline/start")
async def start_pipeline():
    if not pipeline.running:
        asyncio.create_task(pipeline.start())
        return {"status": "started"}
    return {"status": "already_running"}

@app.post("/api/pipeline/stop")
async def stop_pipeline():
    if pipeline.running:
        pipeline.stop()
        return {"status": "stopped"}
    return {"status": "already_stopped"}

@app.on_event("shutdown")
def shutdown_event():
    pipeline.stop()

@app.get("/api/state")
def get_state():
    return {
        "pipeline_running": pipeline.running,
        "interval_seconds": pipeline.interval,
        "vital_skip_enabled": pipeline.vital_skip_enabled,
        "active_websockets": len(manager.active_connections)
    }

@app.get("/api/data/summary")
def get_data_summary():
    """Get summary of stored ML training data."""
    try:
        summary = pipeline.storage.get_raw_data_summary()
        return {"status": "success", "summary": summary}
    except Exception as e:
        return {"status": "error", "error": str(e)}

@app.post("/api/data/export")
def export_ml_data(format: str = "parquet", date: str = None):
    """Export stored data for ML training."""
    try:
        if not date:
            # Use today's date
            from datetime import datetime
            date = datetime.now().strftime("%Y%m%d")

        output_dir = os.path.join(pipeline.settings.argus_root, "data", "exports")
        os.makedirs(output_dir, exist_ok=True)

        filename = f"argus_ml_data_{date}.{format}"
        output_path = os.path.join(output_dir, filename)

        pipeline.storage.export_ml_dataset(output_path, format)

        return {
            "status": "success",
            "message": f"Data exported to {output_path}",
            "file_path": output_path,
            "format": format
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}

@app.get("/")
def read_root():
    return {"message": "A.R.G.U.S is watching."}

@app.websocket("/ws/grid")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket Error: {e}")
        manager.disconnect(websocket)
