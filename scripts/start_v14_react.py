#!/usr/bin/env python3
"""
V14 React Frontend Startup Script
Launches both the V14 backend and React frontend.
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def check_backend_health():
    """Check if V14 backend is running."""
    try:
        import requests
        response = requests.get("http://localhost:8001/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def start_backend():
    """Start the V14 backend server."""
    print("🚀 Starting V14 Backend Server...")
    
    # Change to project root
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    # Start V14 backend
    backend_cmd = [
        "python", "-m", "uvicorn", 
        "api.app_v14_simplified:app", 
        "--host", "0.0.0.0", 
        "--port", "8001",
        "--reload"
    ]
    
    try:
        # Start backend in background
        process = subprocess.Popen(
            backend_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        print(f"📡 V14 Backend starting on http://localhost:8001 (PID: {process.pid})")
        
        # Wait for backend to start
        for i in range(30):  # Wait up to 30 seconds
            if check_backend_health():
                print("✅ V14 Backend is ready!")
                return process
            time.sleep(1)
            print(f"⏳ Waiting for backend... ({i+1}/30)")
        
        print("❌ Backend failed to start within 30 seconds")
        process.terminate()
        return None
        
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return None

def start_react_frontend():
    """Start the React frontend."""
    print("⚛️ Starting React Frontend...")
    
    frontend_dir = Path(__file__).parent / "travel-planner-app"
    
    if not frontend_dir.exists():
        print(f"❌ Frontend directory not found: {frontend_dir}")
        return None
    
    # Change to frontend directory
    os.chdir(frontend_dir)
    
    # Check if node_modules exists
    if not (frontend_dir / "node_modules").exists():
        print("📦 Installing dependencies...")
        install_process = subprocess.run(
            ["npm", "install"],
            capture_output=True,
            text=True
        )
        if install_process.returncode != 0:
            print("❌ Failed to install dependencies")
            print(install_process.stderr)
            return None
    
    # Start React dev server
    frontend_cmd = ["npm", "run", "dev"]
    
    try:
        process = subprocess.Popen(
            frontend_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        print(f"🎨 React frontend starting... (PID: {process.pid})")
        return process
        
    except Exception as e:
        print(f"❌ Failed to start React frontend: {e}")
        return None

def main():
    """Main startup function."""
    print("=" * 60)
    print("🎯 V14 Travel Planner - React Frontend Launcher")
    print("=" * 60)
    
    # Check if V14 backend is already running
    if check_backend_health():
        print("✅ V14 Backend is already running!")
        backend_process = None
    else:
        # Start V14 backend
        backend_process = start_backend()
        if not backend_process:
            print("❌ Failed to start V14 backend")
            sys.exit(1)
    
    # Start React frontend
    frontend_process = start_react_frontend()
    if not frontend_process:
        print("❌ Failed to start React frontend")
        if backend_process:
            backend_process.terminate()
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 V14 Travel Planner - READY!")
    print("=" * 60)
    print("⚛️ React Frontend: http://localhost:5173")
    print("🔗 V14 Backend:    http://localhost:8001")
    print("📊 Health Check:   http://localhost:8001/health")
    print("📈 Metrics:       http://localhost:8001/metrics")
    print("=" * 60)
    print("📱 Open your browser and navigate to: http://localhost:5173")
    print("⚡ Experience V14 performance with React interface!")
    print("💡 Press Ctrl+C to stop both servers")
    print("=" * 60)
    
    try:
        # Keep servers running
        while True:
            time.sleep(1)
            
            # Check if backend process is still running (if we started it)
            if backend_process and backend_process.poll() is not None:
                print("❌ V14 Backend stopped unexpectedly")
                break
            
            # Check if frontend process is still running
            if frontend_process.poll() is not None:
                print("❌ React frontend stopped unexpectedly")
                break
                
    except KeyboardInterrupt:
        print("\n🛑 Shutting down servers...")
        
        # Terminate processes
        if backend_process:
            backend_process.terminate()
            print("✅ V14 Backend stopped")
        
        if frontend_process:
            frontend_process.terminate()
            print("✅ React Frontend stopped")
        
        print("👋 Goodbye!")
    
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        
        # Cleanup
        if backend_process:
            backend_process.terminate()
        if frontend_process:
            frontend_process.terminate()

if __name__ == "__main__":
    main()
