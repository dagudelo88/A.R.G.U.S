import os
import subprocess
import sys
import shutil
import time

def main():
    print("=========================================")
    print("      A.R.G.U.S Initialization Sequence  ")
    print("=========================================")

    root_dir = os.path.dirname(os.path.abspath(__file__))

    # Simple cleanup
    print("[INFO] Cleaning up processes...")
    try:
        subprocess.run(["taskkill", "/F", "/IM", "node.exe"], capture_output=True, timeout=5)
        subprocess.run(["taskkill", "/F", "/IM", "python.exe"], capture_output=True, timeout=5)
    except:
        pass

    time.sleep(2)

    # Start backend
    print("Starting Backend...")
    backend_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    )

    # Start frontend
    print("Starting Frontend...")
    frontend_process = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", "5000"],
        cwd=os.path.join(root_dir, "frontend"),
        shell=True
    )

    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("Shutting down...")
        backend_process.terminate()
        frontend_process.terminate()

if __name__ == "__main__":
    main()