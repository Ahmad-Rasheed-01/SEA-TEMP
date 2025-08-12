"""BTMP binary log file parser.

This module handles parsing of /var/log/btmp binary files which contain
failed login attempts and authentication failures.
"""

import os
import time
import struct
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .login_utils import find_login_log_files, read_binary_records, get_login_log_file_info, clean_binary_string

logger = get_logger()

# BTMP uses the same record structure as WTMP
BTMP_RECORD_SIZE = 384
UT_LINESIZE = 32
UT_NAMESIZE = 32
UT_HOSTSIZE = 256

# Record types (same as WTMP)
UT_UNKNOWN = 0
UT_RUN_LVL = 1
UT_BOOT_TIME = 2
UT_NEW_TIME = 3
UT_OLD_TIME = 4
UT_INIT_PROCESS = 5
UT_LOGIN_PROCESS = 6
UT_USER_PROCESS = 7
UT_DEAD_PROCESS = 8
UT_ACCOUNTING = 9

RECORD_TYPES = {
    UT_UNKNOWN: "unknown",
    UT_RUN_LVL: "run_level",
    UT_BOOT_TIME: "boot_time",
    UT_NEW_TIME: "new_time",
    UT_OLD_TIME: "old_time",
    UT_INIT_PROCESS: "init_process",
    UT_LOGIN_PROCESS: "login_process",
    UT_USER_PROCESS: "user_process",
    UT_DEAD_PROCESS: "dead_process",
    UT_ACCOUNTING: "accounting"
}

def parse_btmp(log_directory="/var/log"):
    """
    Parse BTMP binary log files using structured approach.
    
    Args:
        log_directory (str): Directory containing log files
        
    Returns:
        dict: Structured BTMP data with metadata and parsed entries
    """
    result = {
        "files_processed": [],
        "total_records": 0,
        "parsing_errors": [],
        "metadata": {
            "parser_version": "1.0",
            "log_type": "btmp",
            "description": "Failed login attempts and authentication failures"
        }
    }
    
    try:
        # Find BTMP files
        btmp_files = find_login_log_files(os.path.join(log_directory, "btmp"))
        
        for file_path in btmp_files:
            try:
                file_info = get_login_log_file_info(file_path)
                records = []
                for file_path_rec, record_data, record_num in read_binary_records(file_path, BTMP_RECORD_SIZE):
                    parsed_record = _parse_btmp_record(record_data)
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
                
                logger.info(f"Successfully parsed {len(records)} BTMP records from {file_path}")
                
            except Exception as e:
                error_info = {
                    "file_path": file_path,
                    "error": str(e),
                    "timestamp": time.time()
                }
                result["parsing_errors"].append(error_info)
                logger.error(f"Error parsing BTMP file {file_path}: {e}")
                
    except Exception as e:
        result["collection_error"] = {
            "error": str(e),
            "timestamp": time.time()
        }
        logger.error(f"Error in BTMP parsing: {e}")
        
    return result

def collect_btmp_logs():
    """
    Collect and parse BTMP binary log files (failed login attempts).
    
    Returns:
        dict: BTMP log data with only the original data
    """
    system_utils = SystemUtils()
    
    try:
        # Primary btmp file
        btmp_path = "/var/log/btmp"
        if os.path.exists(btmp_path):
            btmp_result = _parse_btmp_file(btmp_path, system_utils)
            return {"btmpLogs": btmp_result.get("data", [])}
        else:
            return {"btmpLogs": []}
            
    except Exception as e:
        logger.error(f"Error collecting BTMP logs: {str(e)}")
        return {"btmpLogs": []}

def _parse_btmp_file(file_path, system_utils):
    """
    Parse a BTMP binary file.
    
    Args:
        file_path (str): Path to the BTMP file
        system_utils: SystemUtils instance
        
    Returns:
        dict: Parsed BTMP data
    """
    btmp_info = {
        "success": False,
        "file_path": file_path,
        "data": [],
        "file_info": {},
        "parsing_method": "binary"
    }
    
    try:
        # Get file information
        file_stat = os.stat(file_path)
        btmp_info["file_info"] = {
            "size": file_stat.st_size,
            "modified_time": file_stat.st_mtime,
            "access_time": file_stat.st_atime,
            "creation_time": file_stat.st_ctime,
            "permissions": oct(file_stat.st_mode)[-3:],
            "owner_uid": file_stat.st_uid,
            "group_gid": file_stat.st_gid
        }
        
        # Check if file is empty
        if file_stat.st_size == 0:
            btmp_info["success"] = True
            btmp_info["record_count"] = 0
            btmp_info["message"] = "File is empty"
            logger.info(f"BTMP file {file_path} is empty")
            return btmp_info
        
        # Try to parse binary format first
        try:
            with open(file_path, 'rb') as f:
                records = []
                record_count = 0
                
                while True:
                    data = f.read(BTMP_RECORD_SIZE)
                    if len(data) < BTMP_RECORD_SIZE:
                        break
                        
                    record = _parse_btmp_record(data)
                    if record:
                        records.append(record)
                        record_count += 1
                        
                    # Limit to prevent excessive memory usage
                    if record_count >= 1000:
                        break
                        
                btmp_info["data"] = records
                btmp_info["success"] = True
                btmp_info["record_count"] = len(records)
                logger.info(f"Successfully parsed {len(records)} BTMP records from {file_path}")
                
        except (struct.error, IOError) as e:
            # Fallback to using 'lastb' command if binary parsing fails
            logger.warning(f"Binary parsing failed for {file_path}, using 'lastb' command: {e}")
            lastb_output = system_utils.run_command(["lastb", "-f", file_path, "-n", "100"])
            
            if lastb_output.get('success'):
                btmp_info["data"] = _parse_lastb_output(lastb_output.get('stdout', ''))
                btmp_info["success"] = True
                btmp_info["parsing_method"] = "lastb_command"
                btmp_info["fallback_reason"] = str(e)
            else:
                btmp_info["error"] = f"Both binary parsing and 'lastb' command failed: {e}"
                
    except Exception as e:
        btmp_info["error"] = f"Failed to access BTMP file: {str(e)}"
        logger.error(f"Error parsing BTMP file {file_path}: {e}")
        
    return btmp_info

def _parse_btmp_record(data):
    """
    Parse a single BTMP record from binary data.
    
    Args:
        data (bytes): Binary record data
        
    Returns:
        dict: Parsed record or None if invalid
    """
    try:
        # BTMP uses the same structure as WTMP
        format_str = 'h i 32s 4s 32s 256s i i i i 16s 20s'
        unpacked = struct.unpack(format_str, data[:struct.calcsize(format_str)])
        
        ut_type = unpacked[0]
        ut_pid = unpacked[1]
        ut_line = clean_binary_string(unpacked[2])
        ut_id = clean_binary_string(unpacked[3])
        ut_user = clean_binary_string(unpacked[4])
        ut_host = clean_binary_string(unpacked[5])
        ut_session = unpacked[7]
        ut_tv_sec = unpacked[8]
        ut_tv_usec = unpacked[9]
        
        # Skip empty or invalid records
        if ut_type == 0 and not ut_user and not ut_line:
            return None
            
        # Convert timestamp
        timestamp = ut_tv_sec + (ut_tv_usec / 1000000.0)
        
        # Determine failure type based on available information
        failure_type = "unknown_failure"
        if ut_user and not ut_host:
            failure_type = "local_login_failure"
        elif ut_user and ut_host:
            failure_type = "remote_login_failure"
        elif not ut_user and ut_host:
            failure_type = "invalid_user_attempt"
            
        record = {
            "record_type": RECORD_TYPES.get(ut_type, f"unknown_{ut_type}"),
            "record_type_code": ut_type,
            "pid": ut_pid,
            "line": ut_line,
            "terminal_id": ut_id,
            "username": ut_user,
            "hostname": ut_host,
            "session_id": ut_session,
            "timestamp": timestamp,
            "failure_type": failure_type,
            "event_type": "failed_login",
            "extractor": "SEA_BTMP"
        }
        
        return record
        
    except (struct.error, UnicodeDecodeError) as e:
        logger.debug(f"Failed to parse BTMP record: {e}")
        return None

def _parse_lastb_output(lastb_output):
    """
    Parse 'lastb' command output as fallback.
    
    Args:
        lastb_output (str): Output from 'lastb' command
        
    Returns:
        list: Parsed failed login records
    """
    records = []
    lines = lastb_output.strip().split('\n')
    
    for line in lines:
        if not line.strip() or line.startswith('btmp begins') or line.startswith('utmp begins'):
            continue
            
        # Parse lastb command output format
        # username tty      hostname         attempt_time
        parts = line.split()
        if len(parts) >= 4:
            username = parts[0]
            terminal = parts[1]
            
            # Handle different formats
            if len(parts) >= 7:
                hostname = parts[2] if parts[2] != 'console' else 'local'
                attempt_time = ' '.join(parts[3:7])
                additional_info = ' '.join(parts[7:]) if len(parts) > 7 else ''
            else:
                hostname = 'local'
                attempt_time = ' '.join(parts[2:6]) if len(parts) >= 6 else ' '.join(parts[2:])
                additional_info = ''
                
            # Determine failure type
            failure_type = "failed_login"
            if username == "":
                failure_type = "invalid_user"
            elif "ssh" in terminal.lower():
                failure_type = "ssh_failure"
            elif terminal.startswith("tty"):
                failure_type = "console_failure"
                
            record = {
                "username": username,
                "terminal": terminal,
                "hostname": hostname,
                "attempt_time": attempt_time,
                "additional_info": additional_info,
                "failure_type": failure_type,
                "event_type": "failed_login",
                "timestamp": time.time(),
                "extractor": "SEA_BTMP_Lastb",
                "raw_line": line
            }
            records.append(record)
            
    return records

def _analyze_failed_logins(btmp_data):
    """
    Analyze failed login patterns from BTMP data.
    
    Args:
        btmp_data (dict): BTMP data collected
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "total_failed_attempts": 0,
        "unique_usernames": set(),
        "unique_hostnames": set(),
        "failure_types": {},
        "top_failed_users": {},
        "top_attacking_hosts": {},
        "time_analysis": {}
    }
    
    try:
        # Collect all records from different sources
        all_records = []
        
        if btmp_data.get("btmpLogs", {}).get("success"):
            all_records.extend(btmp_data["btmpLogs"].get("data", []))
            
        if btmp_data.get("lastbCommandOutput", {}).get("success"):
            all_records.extend(btmp_data["lastbCommandOutput"].get("data", []))
            
        if btmp_data.get("btmpRotatedLogs"):
            for rotated in btmp_data["btmpRotatedLogs"]:
                if rotated.get("success"):
                    all_records.extend(rotated.get("data", []))
                    
        # Analyze records
        for record in all_records:
            analysis["total_failed_attempts"] += 1
            
            username = record.get("username", "")
            hostname = record.get("hostname", "")
            failure_type = record.get("failure_type", "unknown")
            
            if username:
                analysis["unique_usernames"].add(username)
                analysis["top_failed_users"][username] = analysis["top_failed_users"].get(username, 0) + 1
                
            if hostname and hostname != "local":
                analysis["unique_hostnames"].add(hostname)
                analysis["top_attacking_hosts"][hostname] = analysis["top_attacking_hosts"].get(hostname, 0) + 1
                
            analysis["failure_types"][failure_type] = analysis["failure_types"].get(failure_type, 0) + 1
            
        # Convert sets to lists for JSON serialization
        analysis["unique_usernames"] = list(analysis["unique_usernames"])
        analysis["unique_hostnames"] = list(analysis["unique_hostnames"])
        
        # Sort top lists
        analysis["top_failed_users"] = dict(sorted(analysis["top_failed_users"].items(), key=lambda x: x[1], reverse=True)[:10])
        analysis["top_attacking_hosts"] = dict(sorted(analysis["top_attacking_hosts"].items(), key=lambda x: x[1], reverse=True)[:10])
        
        analysis["analysis_timestamp"] = time.time()
        
    except Exception as e:
        analysis["analysis_error"] = f"Failed to analyze failed logins: {str(e)}"
        logger.error(f"Error analyzing failed logins: {e}")
        
    return analysis
