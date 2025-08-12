"""LASTLOG binary log file parser.

This module handles parsing of /var/log/lastlog binary files which contain
last login information for each user account.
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

# LASTLOG record structure constants
LASTLOG_RECORD_SIZE = 292  # Size of lastlog record
UT_LINESIZE = 32
UT_HOSTSIZE = 256

def parse_lastlog(log_directory="/var/log"):
    """
    Parse LASTLOG binary log files using structured approach.
    
    Args:
        log_directory (str): Directory containing log files
        
    Returns:
        dict: Structured LASTLOG data with metadata and parsed entries
    """
    result = {
        "files_processed": [],
        "total_records": 0,
        "parsing_errors": [],
        "metadata": {
            "parser_version": "1.0",
            "log_type": "lastlog",
            "description": "Last login information for user accounts"
        }
    }
    
    try:
        # Find LASTLOG files
        lastlog_files = find_login_log_files(os.path.join(log_directory, "lastlog"))
        
        for file_path in lastlog_files:
            try:
                file_info = get_login_log_file_info(file_path)
                records = []
                for file_path_rec, record_data, record_num in read_binary_records(file_path, LASTLOG_RECORD_SIZE):
                    parsed_record = _parse_lastlog_record(record_data)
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
                
                logger.info(f"Successfully parsed {len(records)} LASTLOG records from {file_path}")
                
            except Exception as e:
                error_info = {
                    "file_path": file_path,
                    "error": str(e),
                    "timestamp": time.time()
                }
                result["parsing_errors"].append(error_info)
                logger.error(f"Error parsing LASTLOG file {file_path}: {e}")
                
    except Exception as e:
        result["collection_error"] = {
            "error": str(e),
            "timestamp": time.time()
        }
        logger.error(f"Error in LASTLOG parsing: {e}")
        
    return result

def collect_lastlog_logs():
    """
    Collect and parse LASTLOG binary log files.
    
    Returns:
        dict: LASTLOG log data with only the original data
    """
    system_utils = SystemUtils()
    
    try:
        # Primary lastlog file
        lastlog_path = "/var/log/lastlog"
        if os.path.exists(lastlog_path):
            lastlog_result = _parse_lastlog_file(lastlog_path, system_utils)
            return {"lastlogLogs": lastlog_result.get("data", [])}
        else:
            return {"lastlogLogs": []}
            
    except Exception as e:
        logger.error(f"Error collecting LASTLOG logs: {str(e)}")
        return {"lastlogLogs": []}

def _parse_lastlog_file(file_path, system_utils):
    """
    Parse a LASTLOG binary file.
    
    Args:
        file_path (str): Path to the LASTLOG file
        system_utils: SystemUtils instance
        
    Returns:
        dict: Parsed LASTLOG data
    """
    lastlog_info = {
        "success": False,
        "file_path": file_path,
        "data": [],
        "file_info": {},
        "parsing_method": "binary"
    }
    
    try:
        # Get file information
        file_stat = os.stat(file_path)
        lastlog_info["file_info"] = {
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
                
                # LASTLOG is indexed by UID, so we read records at UID * RECORD_SIZE offsets
                while True:
                    offset = uid * LASTLOG_RECORD_SIZE
                    f.seek(offset)
                    data = f.read(LASTLOG_RECORD_SIZE)
                    
                    if len(data) < LASTLOG_RECORD_SIZE:
                        break
                        
                    record = _parse_lastlog_record(data, uid)
                    if record:
                        records.append(record)
                        
                    uid += 1
                    
                    # Limit to prevent excessive processing (most systems have < 65536 UIDs)
                    if uid > 65535 or len(records) >= 1000:
                        break
                        
                lastlog_info["data"] = records
                lastlog_info["success"] = True
                lastlog_info["record_count"] = len(records)
                logger.info(f"Successfully parsed {len(records)} LASTLOG records from {file_path}")
                
        except (struct.error, IOError) as e:
            # Fallback to using 'lastlog' command if binary parsing fails
            logger.warning(f"Binary parsing failed for {file_path}, using 'lastlog' command: {e}")
            lastlog_output = system_utils.run_command(["lastlog", "-t", "365"])
            
            if lastlog_output.get('success'):
                lastlog_info["data"] = _parse_lastlog_command_output(lastlog_output.get('stdout', ''))
                lastlog_info["success"] = True
                lastlog_info["parsing_method"] = "lastlog_command"
                lastlog_info["fallback_reason"] = str(e)
            else:
                lastlog_info["error"] = f"Both binary parsing and 'lastlog' command failed: {e}"
                
    except Exception as e:
        lastlog_info["error"] = f"Failed to access LASTLOG file: {str(e)}"
        logger.error(f"Error parsing LASTLOG file {file_path}: {e}")
        
    return lastlog_info

def _parse_lastlog_record(data, uid):
    """
    Parse a single LASTLOG record from binary data.
    
    Args:
        data (bytes): Binary record data
        uid (int): User ID for this record
        
    Returns:
        dict: Parsed record or None if invalid
    """
    try:
        # LASTLOG structure:
        # struct lastlog {
        #     time_t ll_time;           /* Time of last login */
        #     char   ll_line[UT_LINESIZE]; /* Terminal line */
        #     char   ll_host[UT_HOSTSIZE]; /* Hostname */
        # };
        
        format_str = f'i {UT_LINESIZE}s {UT_HOSTSIZE}s'
        unpacked = struct.unpack(format_str, data[:struct.calcsize(format_str)])
        
        ll_time = unpacked[0]
        ll_line = unpacked[1].decode('utf-8', errors='ignore').rstrip('\x00')
        ll_host = unpacked[2].decode('utf-8', errors='ignore').rstrip('\x00')
        
        # Skip records with no login time (never logged in)
        if ll_time == 0:
            return None
            
        # ll_time is already a Unix timestamp, no conversion needed
        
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
            
        # Determine login type
        login_type = "unknown"
        if ll_line.startswith("tty"):
            login_type = "console"
        elif ll_line.startswith("pts/"):
            login_type = "terminal"
        elif "ssh" in ll_line.lower():
            login_type = "ssh"
        elif ll_line.startswith(":0"):
            login_type = "graphical"
            
        record = {
            "uid": uid,
            "username": username,
            "last_login_time": ll_time,
            "terminal": ll_line,
            "hostname": ll_host if ll_host else "local",
            "login_type": login_type,
            "days_since_login": (time.time() - ll_time) / 86400 if ll_time > 0 else -1,
            "extractor": "SEA_LASTLOG_Binary"
        }
        
        return record
        
    except (struct.error, UnicodeDecodeError) as e:
        logger.debug(f"Failed to parse LASTLOG record for UID {uid}: {e}")
        return None

def _parse_lastlog_command_output(lastlog_output):
    """
    Parse 'lastlog' command output as fallback.
    
    Args:
        lastlog_output (str): Output from 'lastlog' command
        
    Returns:
        list: Parsed last login records
    """
    records = []
    lines = lastlog_output.strip().split('\n')
    
    # Skip header line
    if lines and "Username" in lines[0]:
        lines = lines[1:]
    
    for line in lines:
        if not line.strip():
            continue
            
        # Parse lastlog command output format
        # Username         Port     From             Latest
        parts = line.split()
        if len(parts) >= 1:
            username = parts[0]
            
            if len(parts) >= 4 and "Never logged in" not in line:
                terminal = parts[1] if len(parts) > 1 else ""
                hostname = parts[2] if len(parts) > 2 else "local"
                login_time = ' '.join(parts[3:]) if len(parts) > 3 else ""
                
                # Determine login type
                login_type = "unknown"
                if terminal.startswith("tty"):
                    login_type = "console"
                elif terminal.startswith("pts/"):
                    login_type = "terminal"
                elif "ssh" in terminal.lower():
                    login_type = "ssh"
                elif terminal.startswith(":0"):
                    login_type = "graphical"
                    
                record = {
                    "username": username,
                    "terminal": terminal,
                    "hostname": hostname,
                    "login_time": login_time,
                    "login_type": login_type,
                    "never_logged_in": False,
                    "extractor": "SEA_LASTLOG_Command",
                    "raw_line": line
                }
            else:
                # User never logged in
                record = {
                    "username": username,
                    "terminal": "",
                    "hostname": "",
                    "login_time": "Never logged in",
                    "login_type": "none",
                    "never_logged_in": True,
                    "extractor": "SEA_LASTLOG_Command",
                    "raw_line": line
                }
                
            records.append(record)
            
    return records

def _analyze_last_logins(lastlog_data):
    """
    Analyze last login patterns from LASTLOG data.
    
    Args:
        lastlog_data (dict): LASTLOG data collected
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "total_users_with_logins": 0,
        "users_never_logged_in": 0,
        "recent_logins": [],  # Last 30 days
        "old_logins": [],     # More than 90 days
        "login_types": {},
        "remote_logins": [],
        "suspicious_patterns": []
    }
    
    try:
        current_time = time.time()
        thirty_days_ago = current_time - (30 * 86400)
        ninety_days_ago = current_time - (90 * 86400)
        
        # Collect all records from different sources
        all_records = []
        
        if lastlog_data.get("lastlogLogs", {}).get("success"):
            all_records.extend(lastlog_data["lastlogLogs"].get("data", []))
            
        if lastlog_data.get("lastlogCommandOutput", {}).get("success"):
            all_records.extend(lastlog_data["lastlogCommandOutput"].get("data", []))
            
        # Analyze records
        for record in all_records:
            username = record.get("username", "")
            login_type = record.get("login_type", "unknown")
            hostname = record.get("hostname", "")
            never_logged_in = record.get("never_logged_in", False)
            
            if never_logged_in:
                analysis["users_never_logged_in"] += 1
            else:
                analysis["total_users_with_logins"] += 1
                
                # Analyze login timing
                last_login_time = record.get("last_login_time", 0)
                if isinstance(last_login_time, (int, float)) and last_login_time > 0:
                    if last_login_time > thirty_days_ago:
                        analysis["recent_logins"].append({
                            "username": username,
                            "login_time": last_login_time,
                            "hostname": hostname,
                            "login_type": login_type
                        })
                    elif last_login_time < ninety_days_ago:
                        analysis["old_logins"].append({
                            "username": username,
                            "login_time": last_login_time,
                            "hostname": hostname,
                            "login_type": login_type
                        })
                        
                # Count login types
                analysis["login_types"][login_type] = analysis["login_types"].get(login_type, 0) + 1
                
                # Track remote logins
                if hostname and hostname != "local" and hostname != "":
                    analysis["remote_logins"].append({
                        "username": username,
                        "hostname": hostname,
                        "login_type": login_type,
                        "login_time": last_login_time
                    })
                    
                # Detect suspicious patterns
                if username.startswith("uid_"):
                    analysis["suspicious_patterns"].append({
                        "type": "unknown_uid",
                        "description": f"Login from unknown UID: {username}",
                        "username": username,
                        "hostname": hostname
                    })
                    
        # Sort recent logins by time (most recent first)
        analysis["recent_logins"].sort(key=lambda x: x.get("login_time", 0), reverse=True)
        analysis["recent_logins"] = analysis["recent_logins"][:20]  # Limit to top 20
        
        # Sort old logins by time (oldest first)
        analysis["old_logins"].sort(key=lambda x: x.get("login_time", 0))
        analysis["old_logins"] = analysis["old_logins"][:20]  # Limit to top 20
        
        # Sort remote logins by time (most recent first)
        analysis["remote_logins"].sort(key=lambda x: x.get("login_time", 0), reverse=True)
        analysis["remote_logins"] = analysis["remote_logins"][:20]  # Limit to top 20
        
        analysis["analysis_timestamp"] = current_time
        
    except Exception as e:
        analysis["analysis_error"] = f"Failed to analyze last logins: {str(e)}"
        logger.error(f"Error analyzing last logins: {e}")
        
    return analysis