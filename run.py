import sys
import subprocess
import time
import os

def main():
    print("=========================================================")
    print("Starting ValuSight: Stock Research & Holdability Reporter")
    print("=========================================================")
    
    # Identify python executable in venv
    venv_python = sys.executable
    print(f"Using Python executable: {venv_python}")
    
    # 1. Start FastAPI backend on Port 8000
    backend_cmd = [
        venv_python, 
        "-m", "uvicorn", 
        "backend.main:app", 
        "--host", "0.0.0.0", 
        "--port", "8000"
    ]
    print("\nLaunching FastAPI Backend on port 8000...")
    backend_proc = subprocess.Popen(backend_cmd)
    
    # Give the backend a couple of seconds to spin up
    time.sleep(3)
    
    # 2. Start Streamlit frontend on Port 8501
    frontend_cmd = [
        venv_python, 
        "-m", "streamlit", 
        "run", "frontend/app.py", 
        "--server.port", "8501"
    ]
    print("Launching Streamlit Frontend on port 8501...")
    frontend_proc = subprocess.Popen(frontend_cmd)
    
    print("\nValuSight is running!")
    print("Frontend Dashboard: http://localhost:8501")
    print("Backend API Documentation: http://localhost:8000/docs")
    print("Press Ctrl+C to terminate both servers.")
    
    try:
        while True:
            time.sleep(1)
            # Check if either process exited
            if backend_proc.poll() is not None:
                print("\nFastAPI Backend process exited unexpectedly.")
                break
            if frontend_proc.poll() is not None:
                print("\nStreamlit Frontend process exited unexpectedly.")
                break
    except KeyboardInterrupt:
        print("\n\nReceived shut down signal (Ctrl+C)...")
    finally:
        # Graceful cleanup
        print("Terminating backend server...")
        backend_proc.terminate()
        print("Terminating frontend dashboard...")
        frontend_proc.terminate()
        
        # Wait for termination
        backend_proc.wait()
        frontend_proc.wait()
        print("ValuSight servers stopped successfully.")

if __name__ == "__main__":
    main()
