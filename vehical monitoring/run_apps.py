"""
Launcher script for Vehicle Engine Health Monitoring System
Runs both User and Service Center applications
"""
import subprocess
import sys
import time
import threading
from datetime import datetime

def run_main_system():
    """Run the main monitoring system with sensor simulation"""
    print("🚗 Starting Main Vehicle Monitoring System...")
    try:
        subprocess.run([sys.executable, "main.py"], cwd=".")
    except KeyboardInterrupt:
        print("Main system stopped")

def run_user_app():
    """Run the user/driver application"""
    print("👤 Starting User/Driver Application...")
    try:
        subprocess.run([sys.executable, "user_app.py"], cwd=".")
    except KeyboardInterrupt:
        print("User app stopped")

def run_service_app():
    """Run the service center application"""
    print("🔧 Starting Service Center Application...")
    try:
        subprocess.run([sys.executable, "service_app.py"], cwd=".")
    except KeyboardInterrupt:
        print("Service app stopped")

def main():
    print("=" * 60)
    print("🚗 VEHICLE ENGINE HEALTH MONITORING SYSTEM")
    print("=" * 60)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    print("🎯 This system provides:")
    print("   • Real-time vehicle health monitoring")
    print("   • ML-based anomaly detection")
    print("   • Predictive maintenance alerts")
    print("   • Separate interfaces for users and service centers")
    print()
    print("🌐 Applications will be available at:")
    print("   • Main System API: http://localhost:5000")
    print("   • User/Driver App:  http://localhost:5001")
    print("   • Service Center:   http://localhost:5002")
    print()
    print("⚡ Starting all applications...")
    print("=" * 60)
    
    # Start all applications in separate threads
    threads = []
    
    # Main system thread
    main_thread = threading.Thread(target=run_main_system, daemon=True)
    main_thread.start()
    threads.append(main_thread)
    
    # Wait a moment for main system to initialize
    time.sleep(3)
    
    # User app thread
    user_thread = threading.Thread(target=run_user_app, daemon=True)
    user_thread.start()
    threads.append(user_thread)
    
    # Service app thread
    service_thread = threading.Thread(target=run_service_app, daemon=True)
    service_thread.start()
    threads.append(service_thread)
    
    print("✅ All applications started successfully!")
    print()
    print("📱 Open these URLs in your browser:")
    print("   👤 User Dashboard:    http://localhost:5001")
    print("   🔧 Service Dashboard: http://localhost:5002")
    print("   🔌 API Health Check:  http://localhost:5000/api/health")
    print()
    print("Press Ctrl+C to stop all applications")
    print("=" * 60)
    
    try:
        # Keep the main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down all applications...")
        print("👋 Thank you for using Vehicle Engine Health Monitoring System!")

if __name__ == "__main__":
    main()
