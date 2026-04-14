#!/usr/bin/env python3
"""
SolarPulse AI - Startup Script with Cache Clearing
This script clears Streamlit cache before starting the application
"""

import os
import sys
import shutil
import tempfile
import glob
import subprocess

def clear_streamlit_cache():
    """Clear all Streamlit cache and temporary files"""
    print("🧹 Clearing Streamlit cache...")
    
    try:
        # Clear Streamlit cache directories
        cache_dirs = [
            os.path.join(tempfile.gettempdir(), "streamlit"),
            os.path.expanduser("~/.streamlit"),
            "data/__pycache__",
            "__pycache__"
        ]
        
        for cache_dir in cache_dirs:
            if os.path.exists(cache_dir):
                try:
                    print(f"  Removing: {cache_dir}")
                    shutil.rmtree(cache_dir, ignore_errors=True)
                except Exception as e:
                    print(f"  Warning: Could not remove {cache_dir}: {e}")
        
        # Clear any .cache files
        cache_files = glob.glob("**/.cache*", recursive=True)
        for cache_file in cache_files:
            try:
                print(f"  Removing file: {cache_file}")
                os.remove(cache_file)
            except Exception as e:
                print(f"  Warning: Could not remove {cache_file}: {e}")
        
        print("✅ Cache clearing completed!")
        
    except Exception as e:
        print(f"⚠️ Cache clearing error: {e}")

def main():
    """Main startup function"""
    print("🚀 Starting SolarPulse AI...")
    
    # Clear cache first
    clear_streamlit_cache()
    
    # Start Streamlit app
    print("🌟 Launching Streamlit application...")
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Error starting Streamlit: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
        sys.exit(0)

if __name__ == "__main__":
    main()
