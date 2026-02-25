import os
import subprocess
import sys
import shutil
import time

def kill_processes(root_dir):
    print("🧹 Cleaning up old processes...")
    current_pid = os.getpid()
    
    # Try using psutil first, if available. If not, fallback to taskkill
    try:
        import psutil
        for p in psutil.process_iter(['pid', 'name']):
            try:
                if p.info['name'] and 'python' in p.info['name'].lower() and p.info['pid'] != current_pid:
                    p.kill()
                if p.info['name'] and 'node' in p.info['name'].lower():
                    p.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except ImportError:
        # Fallback if psutil isn't installed yet
        print("   (Psutil not found, using basic cleanup)")
        if os.name == 'nt':
            subprocess.call(["taskkill", "/F", "/IM", "node.exe", "/T"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.call(["pkill", "-f", "node"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def clean_cache(root_dir):
    print("🗑️ Removing __pycache__ and vite cache...")
    for dirpath, dirnames, filenames in os.walk(root_dir):
        if "__pycache__" in dirnames:
            cache_dir = os.path.join(dirpath, "__pycache__")
            shutil.rmtree(cache_dir, ignore_errors=True)
            
    vite_cache = os.path.join(root_dir, "frontend", "node_modules", ".vite")
    if os.path.exists(vite_cache):
        shutil.rmtree(vite_cache, ignore_errors=True)

def check_dependencies(root_dir):
    print("🔍 Checking backend dependencies...")
    req_file = os.path.join(root_dir, "requirements.txt")
    if os.path.exists(req_file):
        subprocess.call([sys.executable, "-m", "pip", "install", "-r", req_file, "--quiet"])
    
    frontend_dir = os.path.join(root_dir, "frontend")
    print("🔍 Checking frontend dependencies...")
    if os.path.exists(os.path.join(frontend_dir, "package.json")):
        subprocess.call(["npm", "install", "--no-fund", "--no-audit"], cwd=frontend_dir, shell=True if os.name == 'nt' else False)

def main():
    print("=========================================")
    print("      A.R.G.U.S Initialization Sequence  ")
    print("=========================================")
    
    root_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 1. Check and install dependencies FIRST (so psutil is available)
    check_dependencies(root_dir)
    
    # 2. Kill old processes
    kill_processes(root_dir)
    time.sleep(1) # wait for ports to free up
    
    # 3. Clean cache directories
    clean_cache(root_dir)
    
    print("🚀 All systems checked. Launching...")
    
    frontend_dir = os.path.join(root_dir, "frontend")
    
    print("\nStarting Backend (Port 8000)...")
    backend_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    )
    
    print("Starting Frontend (Port 5000)...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", "5000"], 
        cwd=frontend_dir,
        shell=True if os.name == 'nt' else False
    )
    
    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down A.R.G.U.S...")
        backend_process.terminate()
        frontend_process.terminate()
        print("Shutdown complete.")

if __name__ == "__main__":
    main()
