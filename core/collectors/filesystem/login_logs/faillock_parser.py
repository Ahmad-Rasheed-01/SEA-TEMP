"""FAILLOCK directory parser.

This module handles parsing of /var/run/faillock/ directory which contains
individual user lockout files managed by pam_faillock.
"""

import os
import time
import struct
import glob
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .login_utils import find_login_log_files, read_binary_records, get_login_log_file_info, clean_binary_string

logger = get_logger()

# FAILLOCK record structure constants
FAILLOCK_RECORD_SIZE = 24  # Size of faillock record

def parse_faillock(log_directory="/var/run/faillock"):
    """
    Parse FAILLOCK directory files using structured approach.
    
    Args:
        log_directory (str): Directory containing faillock files
        
    Returns:
        dict: Structured FAILLOCK data with metadata and parsed entries
    """
    result = {
        "files_processed": [],
        "total_records": 0,
        "parsing_errors": [],
        "metadata": {
            "parser_version": "1.0",
            "log_type": "faillock",
            "description": "Individual user lockout files managed by pam_faillock"
        }
    }
    
    try:
        # Find FAILLOCK files (different approach for directory-based files)
        if os.path.exists(log_directory) and os.path.isdir(log_directory):
            faillock_files = glob.glob(os.path.join(log_directory, "*"))
        else:
            faillock_files = []
        
        for file_path in faillock_files:
            if os.path.isfile(file_path):
                try:
                    file_info = get_login_log_file_info(file_path)
                    records = []
                    for file_path_rec, record_data, record_num in read_binary_records(file_path, FAILLOCK_RECORD_SIZE):
                        parsed_record = _parse_faillock_record(record_data)
                        if parsed_record:
                            records.append(parsed_record)
                    
                    file_data = {
                        "file_path": file_path,
                        "file_info": file_info,
                        "records": records,
                        "record_count": len(records),
                        "parsing_method": "binary",
                        "username": os.path.basename(file_path)
                    }
                    
                    result["files_processed"].append(file_data)
                    result["total_records"] += len(records)
                    
                    logger.info(f"Successfully parsed {len(records)} FAILLOCK records from {file_path}")
                    
                except Exception as e:
                    error_info = {
                        "file_path": file_path,
                        "error": str(e),
                        "timestamp": time.time()
                    }
                    result["parsing_errors"].append(error_info)
                    logger.error(f"Error parsing FAILLOCK file {file_path}: {e}")
                
    except Exception as e:
        result["collection_error"] = {
            "error": str(e),
            "timestamp": time.time()
        }
        logger.error(f"Error in FAILLOCK parsing: {e}")
        
    return result

def collect_faillock_logs():
    """
    Collect and parse FAILLOCK directory files.
    
    Returns:
        dict: FAILLOCK log data with only the original data
    """
    system_utils = SystemUtils()
    
    try:
        # Primary faillock directory
        faillock_dir = "/var/run/faillock"
        if os.path.exists(faillock_dir) and os.path.isdir(faillock_dir):
            faillock_result = _parse_faillock_directory(faillock_dir, system_utils)
            return {"faillockLogs": faillock_result.get("data", [])}
        else:
            return {"faillockLogs": []}
                
    except Exception as e:
        logger.error(f"Error collecting FAILLOCK logs: {str(e)}")
        return {"faillockLogs": []}

def _parse_faillock_directory(directory_path, system_utils):
    """
    Parse a FAILLOCK directory containing user lockout files.
    
    Args:
        directory_path (str): Path to the FAILLOCK directory
        system_utils: SystemUtils instance
        
    Returns:
        dict: Parsed FAILLOCK data
    """
    faillock_info = {
        "success": False,
        "directory_path": directory_path,
        "data": [],
        "directory_info": {},
        "parsing_method": "binary"
    }
    
    try:
        # Get directory information
        dir_stat = os.stat(directory_path)
        faillock_info["directory_info"] = {
            "modified_time": dir_stat.st_mtime,
            "access_time": dir_stat.st_atime,
            "creation_time": dir_stat.st_ctime,
            "permissions": oct(dir_stat.st_mode)[-3:],
            "owner_uid": dir_stat.st_uid,
            "group_gid": dir_stat.st_gid
        }
        
        # Find all user lockout files
        lockout_files = glob.glob(os.path.join(directory_path, "*"))
        lockout_files = [f for f in lockout_files if os.path.isfile(f)]
        
        faillock_info["directory_info"]["total_files"] = len(lockout_files)
        
        records = []
        
        for lockout_file in lockout_files:
            try:
                username = os.path.basename(lockout_file)
                file_data = _parse_faillock_file(lockout_file, username)
                if file_data:
                    records.extend(file_data)
            except Exception as e:
                logger.warning(f"Failed to parse faillock file {lockout_file}: {e}")
                continue
                
        faillock_info["data"] = records
        faillock_info["success"] = True
        faillock_info["record_count"] = len(records)
        
        # Check if no records were found and add empty file message
        if len(records) == 0 and len(lockout_files) > 0:
            faillock_info["message"] = "File is empty"
        
        logger.info(f"Successfully parsed {len(records)} FAILLOCK records from {directory_path}")
                
    except Exception as e:
        faillock_info["error"] = f"Failed to access FAILLOCK directory: {str(e)}"
        logger.error(f"Error parsing FAILLOCK directory {directory_path}: {e}")
        
    return faillock_info

def _parse_faillock_file(file_path, username):
    """
    Parse a single FAILLOCK user file.
    
    Args:
        file_path (str): Path to the user's faillock file
        username (str): Username associated with the file
        
    Returns:
        list: List of parsed failure records
    """
    records = []
    
    try:
        # Get file information
        file_stat = os.stat(file_path)
        file_size = file_stat.st_size
        
        if file_size == 0:
            return records  # Empty file, no failures
            
        with open(file_path, 'rb') as f:
            record_num = 0
            
            while True:
                data = f.read(FAILLOCK_RECORD_SIZE)
                if len(data) < FAILLOCK_RECORD_SIZE:
                    break
                    
                record = _parse_faillock_record(data, username, record_num)
                if record:
                    records.append(record)
                    
                record_num += 1
                
                # Limit to prevent excessive memory usage
                if record_num >= 100:
                    break
                    
    except Exception as e:
        logger.debug(f"Failed to parse faillock file {file_path}: {e}")
        
    return records

def _parse_faillock_record(data, username, record_num):
    """
    Parse a single FAILLOCK record from binary data.
    
    Args:
        data (bytes): Binary record data
        username (str): Username for this record
        record_num (int): Record number in the file
        
    Returns:
        dict: Parsed record or None if invalid
    """
    try:
        # FAILLOCK record structure (simplified):
        # struct faillock_record {
        #     time_t time;      /* Time of failure */
        #     char tty[16];     /* Terminal/source */
        # };
        
        format_str = 'i16s'
        if len(data) >= struct.calcsize(format_str):
            unpacked = struct.unpack(format_str, data[:struct.calcsize(format_str)])
            
            fail_time = unpacked[0]
            tty = unpacked[1].decode('utf-8', errors='ignore').rstrip('\x00')
            
            # Skip invalid records
            if fail_time <= 0:
                return None
                
            # Keep Unix timestamp as is
            
            # Determine failure source type
            source_type = "unknown"
            if tty.startswith("tty"):
                source_type = "console"
            elif tty.startswith("pts/"):
                source_type = "terminal"
            elif "ssh" in tty.lower():
                source_type = "ssh"
            elif tty.startswith(":0"):
                source_type = "graphical"
            elif "." in tty or ":" in tty:  # Likely an IP address
                source_type = "network"
                
            current_time = time.time()
            hours_ago = (current_time - fail_time) / 3600
            
            record = {
                "username": username,
                "failure_time": fail_time,
                "source_tty": tty,
                "source_type": source_type,
                "record_number": record_num,
                "hours_since_failure": round(hours_ago, 2),
                "is_recent": hours_ago < 24,  # Within last 24 hours
                "extractor": "SEA_FAILLOCK_Binary"
            }
            
            return record
        else:
            # Try alternative parsing for different record formats
            if len(data) >= 8:
                # Simple time + source format
                fail_time = struct.unpack('i', data[:4])[0]
                if fail_time > 0:
                    record = {
                        "username": username,
                        "failure_time": fail_time,
                        "source_tty": "unknown",
                        "source_type": "unknown",
                        "record_number": record_num,
                        "hours_since_failure": (time.time() - fail_time) / 3600,
                        "is_recent": (time.time() - fail_time) < 86400,
                        "extractor": "SEA_FAILLOCK_Binary_Alt"
                    }
                    
                    return record
            
        return None
        
    except (struct.error, UnicodeDecodeError) as e:
        logger.debug(f"Failed to parse FAILLOCK record for {username}: {e}")
        return None

def _parse_faillock_command_output(faillock_output):
    """
    Parse 'faillock' command output as fallback.
    
    Args:
        faillock_output (str): Output from 'faillock' command
        
    Returns:
        list: Parsed faillock records
    """
    records = []
    lines = faillock_output.strip().split('\n')
    
    current_user = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Look for user headers
        if line.endswith(":"):
            current_user = line[:-1]
            continue
            
        # Parse failure entries
        if current_user and ("When:" in line or "Source:" in line):
            parts = line.split()
            
            if "When:" in line:
                # Extract timestamp
                when_idx = parts.index("When:")
                if when_idx + 1 < len(parts):
                    timestamp_str = ' '.join(parts[when_idx + 1:])
                    
                    record = {
                        "username": current_user,
                        "failure_time_str": timestamp_str,
                        "source": "unknown",
                        "extractor": "SEA_FAILLOCK_Command",
                        "raw_line": line
                    }
                    
            elif "Source:" in line:
                # Extract source information
                source_idx = parts.index("Source:")
                if source_idx + 1 < len(parts):
                    source = ' '.join(parts[source_idx + 1:])
                    
                    # Update the last record if it exists
                    if records and records[-1]["username"] == current_user:
                        records[-1]["source"] = source
                        records[-1]["source_type"] = _determine_source_type(source)
                    else:
                        record = {
                            "username": current_user,
                            "source": source,
                            "source_type": _determine_source_type(source),
                            "extractor": "SEA_FAILLOCK_Command",
                            "raw_line": line
                        }
                        records.append(record)
                        
    return records

def _determine_source_type(source):
    """
    Determine the type of failure source.
    
    Args:
        source (str): Source string from faillock
        
    Returns:
        str: Source type classification
    """
    if not source or source == "unknown":
        return "unknown"
        
    source_lower = source.lower()
    
    if "tty" in source_lower:
        return "console"
    elif "pts" in source_lower:
        return "terminal"
    elif "ssh" in source_lower:
        return "ssh"
    elif ":0" in source:
        return "graphical"
    elif "." in source and source.replace(".", "").replace(":", "").isdigit():
        return "network_ip"
    else:
        return "other"

def _analyze_faillock_data(faillock_data):
    """
    Analyze faillock data for security insights.
    
    Args:
        faillock_data (dict): FAILLOCK data collected
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "total_users_with_failures": 0,
        "total_failure_attempts": 0,
        "recent_failures": [],  # Last 24 hours
        "failure_sources": {},
        "top_failed_users": {},
        "attack_patterns": [],
        "time_analysis": {
            "failures_by_hour": {},
            "failures_by_day": {}
        }
    }
    
    try:
        # Collect all records from different sources
        all_records = []
        
        if faillock_data.get("faillockLogs", {}).get("success"):
            all_records.extend(faillock_data["faillockLogs"].get("data", []))
            
        if faillock_data.get("faillockCommandOutput", {}).get("success"):
            all_records.extend(faillock_data["faillockCommandOutput"].get("data", []))
            
                
        current_time = time.time()
        twenty_four_hours_ago = current_time - 86400
        
        users_with_failures = set()
        
        # Analyze records
        for record in all_records:
            username = record.get("username", "")
            failure_time = record.get("failure_time", 0)
            source_type = record.get("source_type", "unknown")
            source = record.get("source", "")
            is_recent = record.get("is_recent", False)
            
            analysis["total_failure_attempts"] += 1
            users_with_failures.add(username)
            
            # Count failure sources
            analysis["failure_sources"][source_type] = analysis["failure_sources"].get(source_type, 0) + 1
            
            # Count failures per user
            analysis["top_failed_users"][username] = analysis["top_failed_users"].get(username, 0) + 1
            
            # Track recent failures
            if is_recent or (isinstance(failure_time, (int, float)) and failure_time > twenty_four_hours_ago):
                analysis["recent_failures"].append({
                    "username": username,
                    "failure_time": failure_time,
                    "source": source,
                    "source_type": source_type
                })
                
            # Time analysis
            if isinstance(failure_time, (int, float)) and failure_time > 0:
                dt = datetime.fromtimestamp(failure_time)
                hour_key = dt.strftime("%H")
                day_key = dt.strftime("%Y-%m-%d")
                
                analysis["time_analysis"]["failures_by_hour"][hour_key] = analysis["time_analysis"]["failures_by_hour"].get(hour_key, 0) + 1
                analysis["time_analysis"]["failures_by_day"][day_key] = analysis["time_analysis"]["failures_by_day"].get(day_key, 0) + 1
                
        analysis["total_users_with_failures"] = len(users_with_failures)
        
        # Sort and limit results
        analysis["top_failed_users"] = dict(sorted(analysis["top_failed_users"].items(), key=lambda x: x[1], reverse=True)[:10])
        
        analysis["recent_failures"].sort(key=lambda x: x.get("failure_time", 0), reverse=True)
        analysis["recent_failures"] = analysis["recent_failures"][:20]
        
        # Detect potential attack patterns
        for username, count in analysis["top_failed_users"].items():
            if count > 10:
                analysis["attack_patterns"].append({
                    "type": "brute_force_attempt",
                    "username": username,
                    "failure_count": count,
                    "description": f"User {username} has {count} failed login attempts"
                })
                
        analysis["analysis_timestamp"] = current_time
        
    except Exception as e:
        analysis["analysis_error"] = f"Failed to analyze faillock data: {str(e)}"
        logger.error(f"Error analyzing faillock data: {e}")
        
    return analysis
