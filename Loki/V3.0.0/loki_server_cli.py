#!/usr/bin/env python3
"""
Loki V3.1.0 Enhanced Server CLI Entry Point
Administrative interface for license management and server operations
"""
import sys
import os

# Add the project directory to Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

try:
    from cli.server_cli import cli
    
    if __name__ == '__main__':
        cli()
        
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("Please ensure you have installed all dependencies:")
    print("pip install -r requirements.txt")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error starting server CLI: {e}")
    sys.exit(1)