import os
import subprocess
import sys
import time
import webbrowser

def check_dependencies(root_dir):
    print("[INFO] Checking backend dependencies...")
    req_file = os.path.join(root_dir, "requirements.txt")
    if os.path.exists(req_file):
        subprocess.call([sys.executable, "-m", "pip", "install", "-r", req_file, "--quiet"])

    frontend_dir = os.path.join(root_dir, "frontend")
    print("[INFO] Checking frontend dependencies...")
    if os.path.exists(os.path.join(frontend_dir, "package.json")):
        subprocess.call(["npm", "install", "--no-fund", "--no-audit"], cwd=frontend_dir, shell=True)

def main():
    print("=========================================")
    print("      A.R.G.U.S Initialization Sequence  ")
    print("=========================================")

    root_dir = os.path.dirname(os.path.abspath(__file__))

    # Check dependencies
    check_dependencies(root_dir)

    print("[INFO] Starting services...")

    frontend_dir = os.path.join(root_dir, "frontend")

    print("Starting Backend (Port 8000)...")
    backend_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    )

    time.sleep(1)  # Give backend a moment to start

    print("Starting Frontend (Port 5000)...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", "5000"],
        cwd=frontend_dir,
        shell=True
    )

    print("Services started. Press Ctrl+C to exit.")

    # Give it a moment to boot and open browser
    time.sleep(3)
    print("Opening browser...")
    webbrowser.open("http://localhost:5000")

    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("\n[INFO] Shutting down A.R.G.U.S...")
        backend_process.terminate()
        frontend_process.terminate()
        print("Shutdown complete.")

if __name__ == "__main__":
    main()
