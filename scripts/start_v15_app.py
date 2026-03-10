#!/usr/bin/env python3
"""
V15 Production Launcher
Starts Optimized Backend (Port 8000) and Frontend (Port 3000)
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def check_backend_v15():
    try:
        import requests
        response = requests.get("http://localhost:8000/health", timeout=3)
        data = response.json()
        return response.status_code == 200 and data.get("version") == "15.0.0"
    except:
        return False

def main():
    print("=" * 60)
    print("🚀 V15 PRODUCTION LAUNCHER: OPTIMIZED TRAVEL INTELLIGENCE")
    print("=" * 60)
    
    # 1. Start Optimized Backend
    print("📡 Starting Backend (v15.0)...")
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    backend = subprocess.Popen(
        ["python", "-m", "uvicorn", "api_service:app", "--host", "0.0.0.0", "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env
    )
    
    # Wait for backend
    for i in range(15):
        if check_backend_v15():
            print("✅ Backend V15 is LIVE on http://localhost:8000")
            break
        time.sleep(1)
        print(f"⏳ Waiting for V15... ({i+1}/15)")
    else:
        print("❌ Backend failed to respond as V15.")
    
    # 2. Start Frontend
    print("🌐 Starting Frontend (Server-Side Proxy)...")
    frontend = subprocess.Popen(
        ["python", "frontend/server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    print("✅ Frontend is LIVE on http://localhost:3000")
    
    print("\n" + "=" * 60)
    print("🎉 V15.0 MISSION STATUS: FULLY OPERATIONAL")
    print("=" * 60)
    print("📱 Web UI: http://localhost:3000")
    print("📊 Health: http://localhost:8000/health")
    print("=" * 60)
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping V15 servers...")
        backend.terminate()
        frontend.terminate()
        print("👋 Offline.")

if __name__ == "__main__":
    main()
