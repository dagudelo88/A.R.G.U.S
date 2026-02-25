import os
import subprocess
import sys

def main():
    print("Test script starting...")
    root_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Root dir: {root_dir}")

    print("Killing processes...")
    try:
        subprocess.run(["taskkill", "/F", "/IM", "node.exe"], capture_output=True, timeout=5)
        subprocess.run(["taskkill", "/F", "/IM", "python.exe"], capture_output=True, timeout=5)
        print("Processes killed")
    except Exception as e:
        print(f"Error killing processes: {e}")

    print("Starting backend...")
    try:
        backend_process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print("Backend process started")
    except Exception as e:
        print(f"Failed to start backend: {e}")
        return

    print("Starting frontend...")
    frontend_dir = os.path.join(root_dir, "frontend")
    try:
        frontend_process = subprocess.Popen(
            ["npm", "run", "dev", "--", "--port", "5000"],
            cwd=frontend_dir,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print("Frontend process started")
    except Exception as e:
        print(f"Failed to start frontend: {e}")
        backend_process.terminate()
        return

    print("Services started. Press Ctrl+C to exit.")
    try:
        backend_process.wait()
        frontend_process.wait()
    except KeyboardInterrupt:
        print("Shutting down...")
        backend_process.terminate()
        frontend_process.terminate()

if __name__ == "__main__":
    main()