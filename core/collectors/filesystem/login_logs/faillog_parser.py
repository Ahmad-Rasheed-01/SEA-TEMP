"""FAILLOG binary log file parser.

This module handles parsing of /var/log/faillog binary files which contain
failed login attempt counters and lockout information for each user.
"""

import os
import time
import struct
from datetime import datetime

# Handle Windows compatibility for pwd module
try:
    import pwd
except ImportError:
    pwd = None
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .login_utils import find_login_log_files, read_binary_records, get_login_log_file_info, clean_binary_string

logger = get_logger()

# FAILLOG record structure constants
FAILLOG_RECORD_SIZE = 32  # Size of faillog record

def parse_faillog(log_directory="/var/log"):
    """
    Parse FAILLOG binary log files using structured approach.
    
    Args:
        log_directory (str): Directory containing log files
        
    Returns:
        dict: Structured FAILLOG data with metadata and parsed entries
    """
    result = {
        "files_processed": [],
        "total_records": 0,
        "parsing_errors": [],
        "metadata": {
            "parser_version": "1.0",
            "log_type": "faillog",
            "description": "Failed login attempt counters and lockout information"
        }
    }
    
    try:
        # Find FAILLOG files
        faillog_files = find_login_log_files(os.path.join(log_directory, "faillog"))
        
        for file_path in faillog_files:
            try:
                file_info = get_login_log_file_info(file_path)
                records = []
                for file_path_rec, record_data, record_num in read_binary_records(file_path, FAILLOG_RECORD_SIZE):
                    parsed_record = _parse_faillog_record(record_data)
                    if parsed_record:
                        records.append(parsed_record)
                
                file_data = {
                    "file_path": file_path,
                    "file_info": file_info,
                    "records": records,
                    "record_count": len(records),
                    "parsing_method": "binary"
                }
                
                result["files_processed"].append(file_data)
                result["total_records"] += len(records)
                
                logger.info(f"Successfully parsed {len(records)} FAILLOG records from {file_path}")
                
            except Exception as e:
                error_info = {
                    "file_path": file_path,
                    "error": str(e),
                    "timestamp": time.time()
                }
                result["parsing_errors"].append(error_info)
                logger.error(f"Error parsing FAILLOG file {file_path}: {e}")
                
    except Exception as e:
        result["collection_error"] = {
            "error": str(e),
            "timestamp": time.time()
        }
        logger.error(f"Error in FAILLOG parsing: {e}")
        
    return result

def collect_faillog_logs():
    """
    Collect and parse FAILLOG binary log files.
    
    Returns:
        dict: FAILLOG log data with only the original data
    """
    system_utils = SystemUtils()
    
    try:
        # Primary faillog file
        faillog_path = "/var/log/faillog"
        if os.path.exists(faillog_path):
            faillog_result = _parse_faillog_file(faillog_path, system_utils)
            return {"faillogLogs": faillog_result.get("data", [])}
        else:
            return {"faillogLogs": []}

    except Exception as e:
        logger.error(f"Error collecting FAILLOG logs: {str(e)}")
        return {"faillogLogs": []}

def _parse_faillog_file(file_path, system_utils):
    """
    Parse a FAILLOG binary file.
    
    Args:
        file_path (str): Path to the FAILLOG file
        system_utils: SystemUtils instance
        
    Returns:
        dict: Parsed FAILLOG data
    """
    faillog_info = {
        "success": False,
        "file_path": file_path,
        "data": [],
        "file_info": {},
        "parsing_method": "binary"
    }
    
    try:
        # Get file information
        file_stat = os.stat(file_path)
        faillog_info["file_info"] = {
            "size": file_stat.st_size,
            "modified_time": file_stat.st_mtime,
            "access_time": file_stat.st_atime,
            "creation_time": file_stat.st_ctime,
            "permissions": oct(file_stat.st_mode)[-3:],
            "owner_uid": file_stat.st_uid,
            "group_gid": file_stat.st_gid
        }
        
        # Try to parse binary format first
        try:
            with open(file_path, 'rb') as f:
                records = []
                uid = 0
                
                # FAILLOG is indexed by UID, so we read records at UID * RECORD_SIZE offsets
                while True:
                    offset = uid * FAILLOG_RECORD_SIZE
                    f.seek(offset)
                    data = f.read(FAILLOG_RECORD_SIZE)
                    
                    if len(data) < FAILLOG_RECORD_SIZE:
                        break
                        
                    record = _parse_faillog_record(data, uid)
                    if record:
                        records.append(record)
                        
                    uid += 1
                    
                    # Limit to prevent excessive processing (most systems have < 65536 UIDs)
                    if uid > 65535 or len(records) >= 1000:
                        break
                        
                faillog_info["data"] = records
                faillog_info["success"] = True
                faillog_info["record_count"] = len(records)
                logger.info(f"Successfully parsed {len(records)} FAILLOG records from {file_path}")
                
        except (struct.error, IOError) as e:
            # Fallback to using 'faillog' command if binary parsing fails
            logger.warning(f"Binary parsing failed for {file_path}, using 'faillog' command: {e}")
            faillog_output = system_utils.run_command(["faillog", "-a"])
            
            if faillog_output.get('success'):
                faillog_info["data"] = _parse_faillog_command_output(faillog_output.get('stdout', ''))
                faillog_info["success"] = True
                faillog_info["parsing_method"] = "faillog_command"
                faillog_info["fallback_reason"] = str(e)
            else:
                faillog_info["error"] = f"Both binary parsing and 'faillog' command failed: {e}"
                
    except Exception as e:
        faillog_info["error"] = f"Failed to access FAILLOG file: {str(e)}"
        logger.error(f"Error parsing FAILLOG file {file_path}: {e}")
        
    return faillog_info

def _parse_faillog_record(data, uid):
    """
    Parse a single FAILLOG record from binary data.
    
    Args:
        data (bytes): Binary record data
        uid (int): User ID for this record
        
    Returns:
        dict: Parsed record or None if invalid
    """
    try:
        # FAILLOG structure:
        # struct faillog {
        #     short   fail_cnt;        /* Failure count */
        #     short   fail_max;        /* Maximum failures before lockout */
        #     char    fail_line[12];   /* Last failure tty line */
        #     time_t  fail_time;       /* Last failure time */
        #     long    fail_locktime;   /* Lockout time in seconds */
        # };
        
        format_str = 'hh12sii'
        unpacked = struct.unpack(format_str, data[:struct.calcsize(format_str)])
        
        fail_cnt = unpacked[0]
        fail_max = unpacked[1]
        fail_line = unpacked[2].decode('utf-8', errors='ignore').rstrip('\x00')
        fail_time = unpacked[3]
        fail_locktime = unpacked[4]
        
        # Skip records with no failures
        if fail_cnt == 0 and fail_time == 0:
            return None
            
        # Try to get username from UID
        username = "unknown"
        try:
            if pwd is not None:
                user_info = pwd.getpwuid(uid)
                username = user_info.pw_name
            else:
                username = f"uid_{uid}"
        except KeyError:
            username = f"uid_{uid}"
        except Exception:
            username = f"uid_{uid}"
            
        # Keep Unix timestamp as is
        
        # Determine lockout status
        current_time = time.time()
        is_locked = False
        lockout_remaining = 0
        
        if fail_locktime > 0 and fail_time > 0:
            lockout_end = fail_time + fail_locktime
            if current_time < lockout_end:
                is_locked = True
                lockout_remaining = lockout_end - current_time
                
        # Determine risk level
        risk_level = "low"
        if fail_cnt > 10:
            risk_level = "high"
        elif fail_cnt > 5:
            risk_level = "medium"
        elif fail_cnt > 0:
            risk_level = "low"
            
        record = {
            "uid": uid,
            "username": username,
            "failure_count": fail_cnt,
            "max_failures": fail_max,
            "last_failure_line": fail_line,
            "last_failure_time": fail_time,
            "lockout_time": fail_locktime,
            "is_currently_locked": is_locked,
            "lockout_remaining_seconds": int(lockout_remaining) if lockout_remaining > 0 else 0,
            "risk_level": risk_level,
            "days_since_last_failure": (current_time - fail_time) / 86400 if fail_time > 0 else -1,
            "extractor": "SEA_FAILLOG_Binary"
        }
        
        return record
        
    except (struct.error, UnicodeDecodeError) as e:
        logger.debug(f"Failed to parse FAILLOG record for UID {uid}: {e}")
        return None

def _parse_faillog_command_output(faillog_output):
    """
    Parse 'faillog' command output as fallback.
    
    Args:
        faillog_output (str): Output from 'faillog' command
        
    Returns:
        list: Parsed faillog records
    """
    records = []
    lines = faillog_output.strip().split('\n')
    
    # Skip header line
    if lines and "Login" in lines[0]:
        lines = lines[1:]
    
    for line in lines:
        if not line.strip():
            continue
            
        # Parse faillog command output format
        # Login       Failures Maximum Latest                   On
        parts = line.split()
        if len(parts) >= 1:
            username = parts[0]
            
            failures = 0
            maximum = 0
            latest = ""
            terminal = ""
            
            if len(parts) >= 2 and parts[1].isdigit():
                failures = int(parts[1])
                
            if len(parts) >= 3 and parts[2].isdigit():
                maximum = int(parts[2])
                
            if len(parts) >= 4:
                # Latest time might span multiple parts
                latest_parts = []
                terminal_parts = []
                found_on = False
                
                for i, part in enumerate(parts[3:], 3):
                    if part == "On" or found_on:
                        found_on = True
                        terminal_parts.append(part)
                    else:
                        latest_parts.append(part)
                        
                latest = ' '.join(latest_parts)
                terminal = ' '.join(terminal_parts[1:]) if len(terminal_parts) > 1 else ""
                
            # Determine risk level
            risk_level = "low"
            if failures > 10:
                risk_level = "high"
            elif failures > 5:
                risk_level = "medium"
            elif failures > 0:
                risk_level = "low"
                
            record = {
                "username": username,
                "failure_count": failures,
                "max_failures": maximum,
                "latest_failure": latest,
                "terminal": terminal,
                "risk_level": risk_level,
                "has_failures": failures > 0,
                "extractor": "SEA_FAILLOG_Command",
                "raw_line": line
            }
            
            records.append(record)
            
    return records

def _analyze_faillog_data(faillog_data):
    """
    Analyze faillog data for security insights.
    
    Args:
        faillog_data (dict): FAILLOG data collected
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "total_users_with_failures": 0,
        "total_failure_count": 0,
        "currently_locked_users": [],
        "high_risk_users": [],
        "recent_failures": [],
        "failure_patterns": {},
        "lockout_analysis": {
            "users_with_lockout_configured": 0,
            "average_lockout_time": 0,
            "max_lockout_time": 0
        }
    }
    
    try:
        # Collect all records from different sources
        all_records = []
        
        if faillog_data.get("faillogLogs", {}).get("success"):
            all_records.extend(faillog_data["faillogLogs"].get("data", []))
            
        if faillog_data.get("faillogCommandOutput", {}).get("success"):
            all_records.extend(faillog_data["faillogCommandOutput"].get("data", []))
            
        lockout_times = []
        current_time = time.time()
        seven_days_ago = current_time - (7 * 86400)
        
        # Analyze records
        for record in all_records:
            username = record.get("username", "")
            failure_count = record.get("failure_count", 0)
            risk_level = record.get("risk_level", "low")
            is_locked = record.get("is_currently_locked", False)
            lockout_time = record.get("lockout_time", 0)
            last_failure_time = record.get("last_failure_time", 0)
            
            if failure_count > 0:
                analysis["total_users_with_failures"] += 1
                analysis["total_failure_count"] += failure_count
                
                # Track currently locked users
                if is_locked:
                    analysis["currently_locked_users"].append({
                        "username": username,
                        "failure_count": failure_count,
                        "lockout_remaining": record.get("lockout_remaining_seconds", 0)
                    })
                    
                # Track high-risk users
                if risk_level == "high":
                    analysis["high_risk_users"].append({
                        "username": username,
                        "failure_count": failure_count,
                        "last_failure_time": last_failure_time,
                        "risk_level": risk_level
                    })
                    
                # Track recent failures (last 7 days)
                if isinstance(last_failure_time, (int, float)) and last_failure_time > seven_days_ago:
                    analysis["recent_failures"].append({
                        "username": username,
                        "failure_count": failure_count,
                        "last_failure_time": last_failure_time,
                        "terminal": record.get("last_failure_line", "")
                    })
                    
                # Analyze failure patterns
                if risk_level not in analysis["failure_patterns"]:
                    analysis["failure_patterns"][risk_level] = 0
                analysis["failure_patterns"][risk_level] += 1
                
            # Analyze lockout configuration
            if lockout_time > 0:
                analysis["lockout_analysis"]["users_with_lockout_configured"] += 1
                lockout_times.append(lockout_time)
                
        # Calculate lockout statistics
        if lockout_times:
            analysis["lockout_analysis"]["average_lockout_time"] = sum(lockout_times) / len(lockout_times)
            analysis["lockout_analysis"]["max_lockout_time"] = max(lockout_times)
            
        # Sort lists by relevance
        analysis["high_risk_users"].sort(key=lambda x: x.get("failure_count", 0), reverse=True)
        analysis["high_risk_users"] = analysis["high_risk_users"][:10]  # Top 10
        
        analysis["recent_failures"].sort(key=lambda x: x.get("last_failure_time", 0), reverse=True)
        analysis["recent_failures"] = analysis["recent_failures"][:20]  # Top 20
        
        analysis["currently_locked_users"].sort(key=lambda x: x.get("failure_count", 0), reverse=True)
        
        analysis["analysis_timestamp"] = current_time
        
    except Exception as e:
        analysis["analysis_error"] = f"Failed to analyze faillog data: {str(e)}"
        logger.error(f"Error analyzing faillog data: {e}")
        
    return analysis