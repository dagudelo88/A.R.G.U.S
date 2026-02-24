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

class ConfigModel(BaseModel):
    argus_root: str
    api_key: str

@app.get("/api/config")
def get_config():
    config = load_config()
    return {
        "argus_root": config.get("argus_root", ""),
        "api_key": config.get("api_key", ""),
    }

@app.post("/api/config")
def update_config(config: ConfigModel):
    save_config({
        "argus_root": config.argus_root,
        "api_key": config.api_key,
    })
    return {"status": "success"}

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


@app.get("/")
def read_root():
    return {"message": "A.R.G.U.S is watching."}

@app.websocket("/ws/grid")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # Here we will stream the 500x500 grid data
            # Mocking it for now
            await websocket.send_json({"time": time.time(), "status": "active"})
            await asyncio.sleep(1.0)
    except Exception as e:
        print(f"WebSocket Error: {e}")
    finally:
        print("WebSocket disconnected")
