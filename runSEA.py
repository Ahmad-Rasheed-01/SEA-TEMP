#!/usr/bin/env python3
"""
Launcher for System Evidence Aggregator (SEA)

This script simply runs the main SEA application.
"""

import os
import sys
import subprocess
import signal

def signal_handler(signum, frame):
    """Handle interrupt signals gracefully."""
    print("\nReceived interrupt signal, exiting...")
    sys.exit(0)

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
if hasattr(signal, 'SIGTERM'):
    signal.signal(signal.SIGTERM, signal_handler)

# Get the absolute path to the main.py file in the current directory
main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'main.py')

try:
    # Run the main.py script from the current directory
    result = subprocess.run([sys.executable, main_py], timeout=None)
    sys.exit(result.returncode)
except KeyboardInterrupt:
    print("\nLauncher interrupted by user")
    sys.exit(1)
except subprocess.TimeoutExpired:
    print("\nApplication timed out")
    sys.exit(1)
except Exception as e:
    print(f"\nLauncher error: {e}")
    sys.exit(1)