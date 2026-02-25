import asyncio
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import time

import os
from pydantic import BaseModel
from backend.config_manager import load_config, save_config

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
    interval_seconds: int = 10
    max_runtime_hours: int = 0
    preferred_timezone: str = "America/Bogota"
    vital_skip_enabled: bool = True

@app.get("/api/config")
def get_config():
    config = load_config()
    return {
        "argus_root": config.get("argus_root", ""),
        "api_connections": config.get("api_connections", {}),
        "interval_seconds": config.get("interval_seconds", 10),
        "max_runtime_hours": config.get("max_runtime_hours", 0),
        "preferred_timezone": config.get("preferred_timezone", "America/Bogota"),
        "vital_skip_enabled": config.get("vital_skip_enabled", True),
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
    })
    return {"status": "success"}

class ConnectionTestModel(BaseModel):
    source: str
    api_key: str
    allow_mock: bool = False

import yaml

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
        elif source in ["COINMARKETCAP", "GLASSNODE", "ALPHAVANTAGE", "GOOGLE_TRENDS", "SENTIMENT"] and len(key) > 3: key_valid = True
        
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
                
                # Fetch all mapped metrics to construct a complete grid heat-map
                test_metrics = source_metrics
                fetchers = []
                
                for m in test_metrics:
                    name = m.get("name", "unknown")
                    is_vital = m.get("vital", False)
                    parts = name.split("_")
                    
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
                        fetchers.append(FinnhubFetcher(name, is_vital, symbol, key))
                    elif source == "COINGECKO":
                        coin_id = m.get("coin_id", parts[1] if len(parts) > 1 else "bitcoin")
                        fetchers.append(CoinGeckoFetcher(name, is_vital, coin_id, key))
                    elif source == "COINMARKETCAP":
                        symbol = m.get("symbol", parts[1] if len(parts) > 1 else "BTC")
                        fetchers.append(CoinMarketCapFetcher(name, is_vital, symbol, key))
                    elif source == "WHALEALERT":
                        fetchers.append(WhaleAlertFetcher(name, is_vital, key))
                    elif source == "SEC_EDGAR":
                        cik = m.get("cik", "0000320193")
                        # We use the API Key input field in the UI to capture the User Agent Email required by the SEC
                        fetchers.append(SecEdgarFetcher(name, is_vital, target=cik, email=key))
                    elif source == "GOOGLE_TRENDS":
                        keyword = m.get("keyword", parts[1] if len(parts) > 1 else "bitcoin")
                        fetchers.append(GoogleTrendsFetcher(name, is_vital, keyword, key))
                    elif source == "SENTIMENT":
                        asset = m.get("asset", parts[1] if len(parts) > 1 else "BTC")
                        fetchers.append(SentimentFetcher(name, is_vital, asset, key))
                    else:
                        fetchers.append(MockFetcher(name, is_vital, 0.0))
                
                import asyncio
                sem = asyncio.Semaphore(10)
                async def fetch_with_sem(f):
                    async with sem:
                        return await f.get_value()

                results = await asyncio.gather(*(fetch_with_sem(f) for f in fetchers))
                
                for m, res in zip(test_metrics, results):
                    name = m.get("name")
                    vital = " [VITAL]" if m.get("vital") else ""
                    coords = m.get('region', [0,0,0,0])
                    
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
                        val_str = f"Error: {res.get('error', 'Unknown')}"
                        hex_color = "#ffaa00"
                        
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

        status_msg = f"Operational ({len(mapped_metrics)} targets mapped)"
        if len(mapped_metrics) == 0:
            status_msg = f"Valid Key (0 matching metrics mapped)"

        return {
            "status": "success", 
            "message": status_msg,
            "metrics": mapped_metrics # Pass back to Frontend
        }
            
    except Exception as e:
        return {"status": "error", "error": str(e)}

@app.get("/api/test-config")
async def get_test_config():
    config = load_config()
    api_conns = config.get("api_connections", {})
    
    sources = ["BINANCE", "FRED", "FINNHUB", "COINGECKO", "COINMARKETCAP", "WHALEALERT", "SEC_EDGAR", "ALPHAVANTAGE", "ECB", "GLASSNODE", "GOOGLE_TRENDS", "SENTIMENT"]
    
    tasks = []
    for source in sources:
        key = api_conns.get(source, "")
        if not key and source == "SEC_EDGAR":
            key = "argus_system@example.com"
        req = ConnectionTestModel(source=source, api_key=key, allow_mock=True)
        tasks.append(test_api_connection(req))
            
    results = await asyncio.gather(*tasks)
    
    all_metrics = []
    for res in results:
        if isinstance(res, dict) and res.get("status") == "success":
            all_metrics.extend(res.get("metrics", []))
            
    return {
        "status": "success",
        "message": f"Operational ({len(all_metrics)} targets mapped)",
        "metrics": all_metrics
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
