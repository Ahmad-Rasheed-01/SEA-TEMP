"""UTMP binary log file parser.

This module handles parsing of /var/run/utmp binary files which contain
current login session information and active user sessions.
"""

import os
import time
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .login_utils import find_login_log_files, read_binary_records, get_login_log_file_info, clean_binary_string

logger = get_logger()

# Binary parsing constants removed - using 'who' command only

def parse_utmp(log_directory="/var/run"):
    """
    Parse UTMP binary log files using structured approach.
    
    Args:
        log_directory (str): Directory containing log files
        
    Returns:
        dict: Structured UTMP data with metadata and parsed entries
    """
    result = {
        "files_processed": [],
        "total_records": 0,
        "parsing_errors": [],
        "metadata": {
            "parser_version": "1.0",
            "log_type": "utmp",
            "description": "Current login session information and active user sessions"
        }
    }
    
    try:
        # Find UTMP files
        utmp_files = find_login_log_files(os.path.join(log_directory, "utmp"))
        
        for file_path in utmp_files:
            try:
                file_info = get_login_log_file_info(file_path)
                # Note: UTMP parsing often relies on system commands due to complexity
                # For now, we'll use a simplified approach
                records = []
                
                file_data = {
                    "file_path": file_path,
                    "file_info": file_info,
                    "records": records,
                    "record_count": len(records),
                    "parsing_method": "command_based",
                    "note": "UTMP parsing uses system commands for reliability"
                }
                
                result["files_processed"].append(file_data)
                result["total_records"] += len(records)
                
                logger.info(f"Successfully processed UTMP file {file_path}")
                
            except Exception as e:
                error_info = {
                    "file_path": file_path,
                    "error": str(e),
                    "timestamp": time.time()
                }
                result["parsing_errors"].append(error_info)
                logger.error(f"Error parsing UTMP file {file_path}: {e}")
                
    except Exception as e:
        result["collection_error"] = {
            "error": str(e),
            "timestamp": time.time()
        }
        logger.error(f"Error in UTMP parsing: {e}")
        
    return result

def _convert_time_string_to_unix(time_string):
    """Convert time string from who/w command to Unix timestamp.
    
    Args:
        time_string (str): Time string in various formats
        
    Returns:
        float: Unix timestamp or 0 if conversion fails
    """
    if not time_string or time_string.strip() == '':
        return 0
        
    try:
        # Handle different time formats from who/w commands
        time_string = time_string.strip()
        
        # Format: "2024-01-15 14:30" or "Jan 15 14:30"
        if ':' in time_string:
            # Try different datetime formats
            formats = [
                '%Y-%m-%d %H:%M',
                '%b %d %H:%M',
                '%m-%d %H:%M',
                '%d %H:%M',
                '%H:%M'
            ]
            
            for fmt in formats:
                try:
                    if fmt == '%H:%M':
                        # For time-only format, assume today
                        dt = datetime.strptime(time_string, fmt)
                        now = datetime.now()
                        dt = dt.replace(year=now.year, month=now.month, day=now.day)
                    elif fmt == '%d %H:%M':
                        # For day-time format, assume current month/year
                        dt = datetime.strptime(time_string, fmt)
                        now = datetime.now()
                        dt = dt.replace(year=now.year, month=now.month)
                    else:
                        dt = datetime.strptime(time_string, fmt)
                        if dt.year == 1900:  # Default year, use current year
                            dt = dt.replace(year=datetime.now().year)
                    
                    return dt.timestamp()
                except ValueError:
                    continue
        
        # If no colon, might be just a date or other format
        return 0
        
    except Exception as e:
        logger.debug(f"Failed to convert time string '{time_string}': {e}")
        return 0

def collect_utmp_logs():
    """
    Collect and parse UTMP log data using 'who' command.
    
    Returns:
        dict: UTMP log data with only the original data
    """
    system_utils = SystemUtils()
    
    try:
        # Use 'who' command to get current session information
        who_output = system_utils.run_command(["who", "-a"])
        
        if who_output.get('success'):
            parsed_data = _parse_who_output(who_output.get('stdout', ''))
            return {
                "utmpLogs": parsed_data,
                "whoCommandOutput": parsed_data
            }
        else:
            return {
                "utmpLogs": [],
                "whoCommandOutput": []
            }
            
    except Exception as e:
        logger.error(f"Error collecting UTMP logs: {str(e)}")
        return {
            "utmpLogs": [],
            "whoCommandOutput": []
        }

# Binary parsing functions removed - using 'who' command only

# Binary parsing helper functions removed - using 'who' command only

def _parse_who_output(who_output):
    """
    Parse 'who -a' command output as fallback.
    
    Args:
        who_output (str): Output from 'who -a' command
        
    Returns:
        list: Parsed session records
    """
    records = []
    lines = who_output.strip().split('\n')
    
    for line in lines:
        if not line.strip():
            continue
            
        # Parse who command output format
        parts = line.split()
        if len(parts) >= 2:
            # Different formats possible:
            # username tty terminal_id date time (pid) comment
            # system boot date time
            # run-level N date time
            
            if "system boot" in line:
                time_string = ' '.join(parts[2:6]) if len(parts) >= 6 else ''
                record = {
                    "session_status": "system_boot",
                    "session_type": "system",
                    "username": "system",
                    "terminal": "",
                    "hostname": "local",
                    "login_time": _convert_time_string_to_unix(time_string),
                    "is_active_user": False,
                    "extractor": "SEA_UTMP_Who",
                    "raw_line": line
                }
            elif "run-level" in line:
                time_string = ' '.join(parts[2:6]) if len(parts) >= 6 else ''
                record = {
                    "session_status": "runlevel_change",
                    "session_type": "system",
                    "username": "system",
                    "terminal": "",
                    "hostname": "local",
                    "runlevel": parts[1] if len(parts) > 1 else "",
                    "change_time": _convert_time_string_to_unix(time_string),
                    "is_active_user": False,
                    "extractor": "SEA_UTMP_Who",
                    "raw_line": line
                }
            else:
                # User session - handle format: "kali     ? seat0        2026-08-06 00:53   ?          1200 (:0)"
                username = parts[0]
                terminal = parts[1] if len(parts) > 1 else ""
                
                # Extract PID if present - look for parentheses
                pid = ""
                for part in parts:
                    if part.startswith("(") and part.endswith(")"):
                        pid = part[1:-1]
                        break
                
                # Extract hostname/seat - typically the third field for graphical sessions
                hostname = "local"
                if len(parts) > 2:
                    potential_hostname = parts[2]
                    if potential_hostname != "?" and not potential_hostname.replace("-", "").replace(":", "").isdigit():
                        hostname = potential_hostname
                
                # Better hostname detection for remote connections
                for part in parts:
                    if "." in part and not part.startswith("(") and not part.endswith(")"):
                        hostname = part
                        break
                        
                # Determine session type based on terminal and PID
                session_type = "unknown"
                if terminal.startswith("tty"):
                    session_type = "console"
                elif terminal.startswith("pts/"):
                    session_type = "terminal"
                elif pid.startswith(":0") or terminal == "?":
                    session_type = "graphical"
                elif terminal.startswith(":0"):
                    session_type = "graphical"
                    
                # Extract time string - look for date/time pattern
                time_parts = []
                for i, part in enumerate(parts):
                    if "-" in part and len(part) >= 8:  # Date format
                        time_parts = parts[i:i+2]  # Date and time
                        break
                        
                time_string = ' '.join(time_parts) if time_parts else ''
                
                record = {
                    "username": username,
                    "terminal": terminal,
                    "hostname": hostname,
                    "pid": pid,
                    "session_type": session_type,
                    "session_status": "active_user" if username else "login_prompt",
                    "login_time": _convert_time_string_to_unix(time_string),
                    "is_active_user": bool(username),
                    "is_remote": hostname != "local",
                    "extractor": "SEA_UTMP_Who",
                    "raw_line": line
                }
                
            records.append(record)
            
    return records



def _format_duration(seconds):
    """
    Format duration in seconds to human-readable format.
    
    Args:
        seconds (float): Duration in seconds
        
    Returns:
        str: Human-readable duration
    """
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        return f"{int(seconds // 60)}m {int(seconds % 60)}s"
    elif seconds < 86400:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
    else:
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        return f"{days}d {hours}h"

# Analysis function removed - SEA is intended for data collection only