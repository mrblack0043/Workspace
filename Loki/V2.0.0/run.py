#!/usr/bin/env python3
"""
Loki Bot Enhanced - Startup Script
Run this script to start the enhanced Loki Bot with web interface
"""

import os
import sys
import subprocess
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        'telethon', 'requests', 'flask', 'flask-socketio', 'eventlet'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n📦 Installing missing packages...")
        
        try:
            subprocess.check_call([
                sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
            ])
            print("✅ Dependencies installed successfully!")
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies. Please run:")
            print("   pip install -r requirements.txt")
            return False
    
    return True

def check_files():
    """Check if required files exist"""
    required_files = [
        'loki_enhanced.py',
        'web_interface.py',
        'requirements.txt',
        'templates/index.html',
        'static/css/style.css',
        'static/js/main.js'
    ]
    
    missing_files = []
    
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing required files:")
        for file_path in missing_files:
            print(f"   - {file_path}")
        return False
    
    return True

def start_web_interface():
    """Start the web interface"""
    print("🚀 Starting Loki Bot Enhanced Web Interface...")
    print("📊 Dashboard: http://localhost:5000")
    print("🔧 Configuration: http://localhost:5000/config")
    print("📝 Logs: http://localhost:5000/logs")
    print("=" * 60)
    
    try:
        # Start the web interface
        os.system('python web_interface.py')
    except KeyboardInterrupt:
        print("\n👋 Shutting down Loki Bot Enhanced...")
    except Exception as e:
        print(f"❌ Error starting web interface: {e}")

def start_bot_only():
    """Start only the bot without web interface"""
    print("🤖 Starting Loki Bot Enhanced (Console Mode)...")
    print("Press Ctrl+C to stop the bot")
    print("=" * 60)
    
    try:
        os.system('python loki_enhanced.py')
    except KeyboardInterrupt:
        print("\n👋 Shutting down Loki Bot...")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")

def main():
    """Main function"""
    print("🔥 Loki Bot V2.0.0 Enhanced - Startup Script")
    print("=" * 60)
    
    # Check files
    if not check_files():
        print("❌ Setup incomplete. Please ensure all files are present.")
        return
    
    # Check dependencies
    if not check_dependencies():
        print("❌ Dependency check failed.")
        return
    
    print("✅ All checks passed!")
    print("\nChoose startup mode:")
    print("1. Web Interface (Recommended) - Full dashboard with controls")
    print("2. Console Mode - Bot only, no web interface")
    print("3. Exit")
    
    while True:
        try:
            choice = input("\nEnter your choice (1-3): ").strip()
            
            if choice == '1':
                # Open browser after a short delay
                import threading
                def open_browser():
                    time.sleep(3)
                    try:
                        webbrowser.open('http://localhost:5000')
                    except:
                        pass
                
                browser_thread = threading.Thread(target=open_browser, daemon=True)
                browser_thread.start()
                
                start_web_interface()
                break
            elif choice == '2':
                start_bot_only()
                break
            elif choice == '3':
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid choice. Please enter 1, 2, or 3.")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()