import subprocess
import sys
import os
import time
import webbrowser

def main():
    print("Starting A.R.G.U.S...")
    
    # Define paths
    root_dir = os.path.dirname(os.path.abspath(__file__))
    frontend_dir = os.path.join(root_dir, "frontend")
    backend_dir = os.path.join(root_dir, "backend")
    
    # Start backend
    print("Starting Backend (FastAPI on port 5000)...")
    backend_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "5000"],
        cwd=root_dir
    )
    
    # Start frontend
    print("Starting Frontend (Vite on port 5173)...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd=frontend_dir,
        shell=True if os.name == 'nt' else False
    )
    
    # Give it a second to boot and open browser
    time.sleep(2)
    print("Opening browser...")
    webbrowser.open("http://localhost:5173")
    
    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\nShutting down A.R.G.U.S...")
        backend_process.terminate()
        frontend_process.terminate()
        backend_process.wait()
        frontend_process.wait()
        print("Shutdown complete.")

if __name__ == "__main__":
    main()
