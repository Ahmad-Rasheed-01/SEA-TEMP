"""WTMP binary log file parser.

This module handles parsing of /var/log/wtmp binary files which contain
login and logout records for all users.
"""

import os
import time
import struct
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .login_utils import find_login_log_files, read_all_login_log_files, get_login_log_file_info, parse_binary_timestamp, clean_binary_string

logger = get_logger()

# WTMP record structure constants
WTMP_RECORD_SIZE = 384  # Size of utmp/wtmp record
UT_LINESIZE = 32
UT_NAMESIZE = 32
UT_HOSTSIZE = 256

# Record types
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

def parse_wtmp(log_path):
    """
    Parse WTMP binary log entries into structured format.
    
    Args:
        log_path (str): Path to the WTMP log file
        
    Returns:
        dict: Structured WTMP data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "wtmp",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "user_sessions": 0,
            "boot_records": 0,
            "login_processes": 0,
            "dead_processes": 0,
            "users": set(),
            "terminals": set(),
            "hosts": set()
        }
    }
    
    try:
        # Get information about all available log files
        log_file_info = get_login_log_file_info(log_path)
        result["log_files_info"] = log_file_info
        
        if log_file_info["total_files"] == 0:
            result["status"] = "file_not_found"
            return result
        
        # Process all log files (current and rotated)
        global_record_num = 0
        for file_path, record_data, record_num in read_all_login_log_files(log_path, WTMP_RECORD_SIZE):
            if not record_data:
                continue
            
            global_record_num += 1
            
            # Parse the binary record
            record = _parse_wtmp_record(record_data)
            if record:
                record["source_file"] = file_path
                record["record_number"] = global_record_num
                result["entries"].append(record)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                record_type = record.get("record_type", "unknown")
                if record_type == "user_process":
                    result["statistics"]["user_sessions"] += 1
                elif record_type == "boot_time":
                    result["statistics"]["boot_records"] += 1
                elif record_type == "login_process":
                    result["statistics"]["login_processes"] += 1
                elif record_type == "dead_process":
                    result["statistics"]["dead_processes"] += 1
                
                if record.get("username"):
                    result["statistics"]["users"].add(record["username"])
                if record.get("terminal"):
                    result["statistics"]["terminals"].add(record["terminal"])
                if record.get("hostname"):
                    result["statistics"]["hosts"].add(record["hostname"])
            else:
                # Handle malformed records
                entry = {
                    "source_file": file_path,
                    "record_number": global_record_num,
                    "timestamp": None,
                    "record_type": "unknown",
                    "username": None,
                    "terminal": None,
                    "hostname": None,
                    "parse_error": "malformed_record"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                
    except Exception as e:
        logger.error(f"Error parsing WTMP: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    # Check if all files are empty (no entries found)
    if result["statistics"]["total_entries"] == 0 and result["status"] == "success":
        # Check if files exist but are empty
        if log_file_info.get("total_size", 0) == 0:
            result["message"] = "All WTMP log files are empty - no records to parse"
            logger.info(f"All WTMP log files at {log_path} are empty")
        else:
            result["message"] = "No valid WTMP records found in log files"
            logger.info(f"No valid WTMP records found in {log_path}")
    
    # Convert sets to lists for JSON serialization
    result["statistics"]["users"] = list(result["statistics"]["users"])
    result["statistics"]["terminals"] = list(result["statistics"]["terminals"])
    result["statistics"]["hosts"] = list(result["statistics"]["hosts"])
    
    return result


def collect_wtmp_logs():
    """
    Collect and parse WTMP binary log files.
    
    Returns:
        dict: WTMP log data with only the original data
    """
    wtmp_path = "/var/log/wtmp"
    parsed_data = parse_wtmp(wtmp_path)
    
    # Return only the original data
    return {"wtmpLogs": parsed_data.get("entries", [])}

def _parse_wtmp_file(file_path, system_utils):
    """
    Parse a WTMP binary file.
    
    Args:
        file_path (str): Path to the WTMP file
        system_utils: SystemUtils instance
        
    Returns:
        dict: Parsed WTMP data
    """
    wtmp_info = {
        "success": False,
        "file_path": file_path,
        "data": [],
        "file_info": {},
        "parsing_method": "binary"
    }
    
    try:
        # Get file information
        file_stat = os.stat(file_path)
        wtmp_info["file_info"] = {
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
            wtmp_info["success"] = True
            wtmp_info["record_count"] = 0
            wtmp_info["message"] = "File is empty - no WTMP records to parse"
            logger.info(f"WTMP file {file_path} is empty")
            return wtmp_info
        
        # Try to parse binary format first
        try:
            with open(file_path, 'rb') as f:
                records = []
                record_count = 0
                
                while True:
                    data = f.read(WTMP_RECORD_SIZE)
                    if len(data) < WTMP_RECORD_SIZE:
                        break
                        
                    record = _parse_wtmp_record(data)
                    if record:
                        records.append(record)
                        record_count += 1
                        
                    # Limit to prevent excessive memory usage
                    if record_count >= 1000:
                        break
                        
                wtmp_info["data"] = records
                wtmp_info["success"] = True
                wtmp_info["record_count"] = len(records)
                logger.info(f"Successfully parsed {len(records)} WTMP records from {file_path}")
                
        except (struct.error, IOError) as e:
            # Binary parsing failed - no fallback available
            logger.error(f"Binary parsing failed for {file_path}: {e}")
            wtmp_info["error"] = f"Binary parsing failed: {str(e)}"
            wtmp_info["success"] = False
                
    except Exception as e:
        wtmp_info["error"] = f"Failed to access WTMP file: {str(e)}"
        logger.error(f"Error parsing WTMP file {file_path}: {e}")
        
    return wtmp_info

def _parse_wtmp_record(data):
    """
    Parse a single WTMP record from binary data.
    Enhanced version with better error handling and multiple format support.
    
    Args:
        data (bytes): Binary record data
        
    Returns:
        dict: Parsed record or None if invalid
    """
    if len(data) < WTMP_RECORD_SIZE:
        return None
        
    try:
        # WTMP/UTMP structure (Linux x86_64)
        # struct utmp {
        #     short   ut_type;              /* Type of record */
        #     pid_t   ut_pid;               /* PID of login process */
        #     char    ut_line[UT_LINESIZE]; /* Device name of tty - "/dev/" */
        #     char    ut_id[4];             /* Terminal name suffix */
        #     char    ut_user[UT_NAMESIZE]; /* Username */
        #     char    ut_host[UT_HOSTSIZE]; /* Hostname for remote login */
        #     struct  exit_status ut_exit;  /* Exit status (2 shorts) */
        #     long    ut_session;           /* Session ID */
        #     struct  timeval ut_tv;        /* Time entry was made (2 longs) */
        #     int32_t ut_addr_v6[4];        /* Internet address of remote host */
        #     char    __unused[20];         /* Reserved for future use */
        # };
        
        # Try primary format (Linux x86_64)
        try:
            format_str = 'h i 32s 4s 32s 256s h h i l l 4i 20s'
            if struct.calcsize(format_str) <= len(data):
                unpacked = struct.unpack(format_str, data[:struct.calcsize(format_str)])
                
                ut_type = unpacked[0]
                ut_pid = unpacked[1]
                ut_line = clean_binary_string(unpacked[2])
                ut_id = clean_binary_string(unpacked[3])
                ut_user = clean_binary_string(unpacked[4])
                ut_host = clean_binary_string(unpacked[5])
                ut_exit_status = unpacked[6]
                ut_exit_termination = unpacked[7]
                ut_session = unpacked[8]
                ut_tv_sec = unpacked[9]
                ut_tv_usec = unpacked[10]
                
            else:
                raise struct.error("Primary format size mismatch")
                
        except struct.error:
            # Fallback to simplified format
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
        
        # Validate record type
        if ut_type < 0 or ut_type > 10:
            return None
            
        # Skip empty or invalid records
        if ut_type == 0 and not ut_user and not ut_line:
            return None
            
        # Convert and validate timestamp using utility function
        timestamp = None
        try:
            if ut_tv_sec > 0 and ut_tv_sec < 2147483647:  # Valid Unix timestamp range
                timestamp = ut_tv_sec + (ut_tv_usec / 1000000.0) if ut_tv_usec >= 0 else ut_tv_sec
                timestamp = int(timestamp)
        except (ValueError, OSError, OverflowError):
            timestamp = None
        
        record = {
            "timestamp": timestamp,
            "record_type": RECORD_TYPES.get(ut_type, f"unknown_{ut_type}"),
            "record_type_code": ut_type,
            "pid": ut_pid if ut_pid >= 0 else None,
            "terminal": ut_line if ut_line else None,
            "terminal_id": ut_id if ut_id else None,
            "username": ut_user if ut_user else None,
            "hostname": ut_host if ut_host else None,
            "session_id": ut_session if 'ut_session' in locals() else None,
            "extractor": "SEA_WTMP"
        }
        
        return record
        
    except (struct.error, UnicodeDecodeError, ValueError) as e:
        logger.debug(f"Failed to parse WTMP record: {e}")
        return None

# _parse_utmpdump_output function removed - no longer needed since utmpdump dependency was removed