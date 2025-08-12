"""Browser utilities module.

This module provides common utilities for browser data collection,
including profile detection and timestamp conversion functions.
"""

import os
import glob
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from infrastructure.logging import get_logger


def convert_timestamp(timestamp: int, timestamp_type: str = 'microseconds') -> Optional[float]:
    """Convert browser timestamp to Unix timestamp.
    
    Args:
        timestamp: The timestamp to convert
        timestamp_type: Type of timestamp ('microseconds', 'seconds', 'webkit')
        
    Returns:
        Unix timestamp (float) or None if conversion fails
    """
    try:
        if timestamp_type == 'microseconds':
            # Firefox timestamps (microseconds since epoch)
            return timestamp / 1_000_000
        elif timestamp_type == 'webkit':
            # Chrome/WebKit timestamps (microseconds since Jan 1, 1601)
            webkit_epoch = datetime(1601, 1, 1, tzinfo=timezone.utc)
            converted_datetime = webkit_epoch + datetime.timedelta(microseconds=timestamp)
            return converted_datetime.timestamp()
        elif timestamp_type == 'seconds':
            # Unix timestamp in seconds
            return float(timestamp)
        else:
            return None
    except (ValueError, OSError, OverflowError):
        return None


def find_browser_profiles(browser_type: str, base_dirs: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Find browser profile directories.
    
    Args:
        browser_type: Type of browser ('firefox', 'chrome', 'chromium')
        base_dirs: Optional list of base directories to search
        
    Returns:
        List of profile information dictionaries
    """
    logger = get_logger()
    profiles = []
    
    if base_dirs is None:
        # Default search paths for different browsers
        if browser_type == 'firefox':
            base_dirs = [
                os.path.expanduser("~/.mozilla/firefox"),
                "/home/*/.mozilla/firefox",
                "/root/.mozilla/firefox"
            ]
        elif browser_type in ['chrome', 'chromium']:
            base_dirs = [
                os.path.expanduser("~/.config/google-chrome"),
                os.path.expanduser("~/.config/chromium"),
                "/home/*/.config/google-chrome",
                "/home/*/.config/chromium"
            ]
        else:
            logger.warning(f"Unknown browser type: {browser_type}")
            return profiles
    
    try:
        for base_pattern in base_dirs:
            # Handle glob patterns
            if '*' in base_pattern:
                matching_dirs = glob.glob(base_pattern)
            else:
                matching_dirs = [base_pattern] if os.path.isdir(base_pattern) else []
            
            for base_dir in matching_dirs:
                if not os.path.isdir(base_dir):
                    continue
                    
                try:
                    for entry in os.listdir(base_dir):
                        entry_path = os.path.join(base_dir, entry)
                        
                        if not os.path.isdir(entry_path):
                            continue
                        
                        # Firefox profile detection
                        if browser_type == 'firefox':
                            if (entry.endswith(".default") or 
                                entry.endswith(".default-release") or
                                entry.endswith(".default-esr")):
                                
                                profile_info = {
                                    'browser': 'firefox',
                                    'profile_name': entry,
                                    'profile_path': entry_path,
                                    'base_dir': base_dir,
                                    'last_modified': os.path.getmtime(entry_path)
                                }
                                profiles.append(profile_info)
                        
                        # Chrome/Chromium profile detection
                        elif browser_type in ['chrome', 'chromium']:
                            if (entry.startswith("Default") or 
                                entry.startswith("Profile ")):
                                
                                profile_info = {
                                    'browser': browser_type,
                                    'profile_name': entry,
                                    'profile_path': entry_path,
                                    'base_dir': base_dir,
                                    'last_modified': os.path.getmtime(entry_path)
                                }
                                profiles.append(profile_info)
                                
                except (PermissionError, OSError) as e:
                    logger.warning(f"Cannot access directory {base_dir}: {e}")
                    continue
                    
    except Exception as e:
        logger.error(f"Error finding {browser_type} profiles: {e}")
    
    logger.info(f"Found {len(profiles)} {browser_type} profiles")
    return profiles


def get_user_home_directories() -> List[str]:
    """Get list of user home directories from /etc/passwd.
    
    Returns:
        List of home directory paths
    """
    logger = get_logger()
    home_dirs = []
    
    try:
        with open("/etc/passwd", "r") as f:
            for line in f:
                if "/home/" in line and "/bin/" in line:
                    parts = line.strip().split(":")
                    if len(parts) > 5 and os.path.exists(parts[5]):
                        home_dirs.append(parts[5])
    except (FileNotFoundError, PermissionError) as e:
        logger.warning(f"Cannot read /etc/passwd: {e}")
    
    return home_dirs


def safe_sqlite_connect(db_path: str, timeout: float = 10.0):
    """Safely connect to SQLite database with timeout and read-only mode.
    
    Args:
        db_path: Path to SQLite database
        timeout: Connection timeout in seconds
        
    Returns:
        SQLite connection object or None if connection fails
    """
    logger = get_logger()
    
    if not os.path.exists(db_path):
        logger.warning(f"Database file does not exist: {db_path}")
        return None
    
    try:
        import sqlite3
        # Open in read-only mode to avoid locking issues
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=timeout)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        return conn
    except sqlite3.Error as e:
        logger.error(f"Failed to connect to database {db_path}: {e}")
        return None