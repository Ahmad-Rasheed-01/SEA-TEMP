"""Audit log parser for structured log analysis.

This module parses /var/log/audit/audit.log entries into structured format
for system audit and security event analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_audit_log(log_path):
    """
    Parse audit log entries into structured format.
    
    Args:
        log_path (str): Path to the audit.log file
        
    Returns:
        dict: Structured audit log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "audit",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "record_types": {},
            "users": {},
            "processes": {},
            "files_accessed": {},
            "syscalls": {},
            "security_events": {
                "authentication_events": 0,
                "authorization_events": 0,
                "file_access_events": 0,
                "process_events": 0,
                "network_events": 0,
                "configuration_changes": 0,
                "privilege_escalations": 0,
                "suspicious_activities": []
            },
            "time_range": {
                "start": None,
                "end": None
            }
        }
    }
    
    # Audit log pattern: type=RECORD_TYPE msg=audit(timestamp:serial): key=value pairs
    audit_pattern = re.compile(r'^type=(\w+)\s+msg=audit\((\d+\.\d+):(\d+)\):\s*(.*)$')
    
    try:
        # Get information about all available log files
        log_file_info = get_log_file_info(log_path)
        result["log_files_info"] = log_file_info
        
        if log_file_info["total_files"] == 0:
            result["status"] = "file_not_found"
            return result
        
        # Process all log files (current and rotated)
        global_line_num = 0
        for file_path, line, file_line_num in read_all_log_files(log_path):
            if not line:
                continue
            
            global_line_num += 1
                    
            match = audit_pattern.match(line)
            if match:
                record_type, timestamp_str, serial, data = match.groups()
                
                # Convert timestamp
                timestamp = float(timestamp_str)
                datetime_obj = datetime.fromtimestamp(timestamp)
                
                # Parse key-value pairs from data
                parsed_data = _parse_audit_data(data)
                
                # Analyze the audit record
                analysis = _analyze_audit_record(record_type, parsed_data)
                
                entry = {
                    "source_file": file_path,
                    "record_type": record_type,
                    "timestamp": timestamp,
                    "datetime": datetime_obj.isoformat(),
                    "serial": int(serial),
                    "parsed_data": parsed_data,
                    "event_category": analysis["event_category"],
                    "security_level": analysis["security_level"],
                    "user_info": analysis["user_info"],
                    "process_info": analysis["process_info"],
                    "file_info": analysis["file_info"],
                    "network_info": analysis["network_info"],
                    "syscall_info": analysis["syscall_info"],
                    "summary": analysis["summary"]
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                # Track record types
                if record_type in result["statistics"]["record_types"]:
                    result["statistics"]["record_types"][record_type] += 1
                else:
                    result["statistics"]["record_types"][record_type] = 1
                
                # Track time range
                if (result["statistics"]["time_range"]["start"] is None or 
                    timestamp < result["statistics"]["time_range"]["start"]):
                    result["statistics"]["time_range"]["start"] = timestamp
                
                if (result["statistics"]["time_range"]["end"] is None or 
                    timestamp > result["statistics"]["time_range"]["end"]):
                    result["statistics"]["time_range"]["end"] = timestamp
                
                # Update category-specific statistics
                _update_statistics(result, entry, analysis)
            
            else:
                # Handle malformed lines
                entry = {
                    "record_type": "unknown",
                    "timestamp": None,
                    "datetime": None,
                    "serial": None,
                    "parsed_data": {},
                    "event_category": "unknown",
                    "security_level": "low",
                    "user_info": {},
                    "process_info": {},
                    "file_info": {},
                    "network_info": {},
                    "syscall_info": {},
                    "summary": "Malformed audit log entry",
                    "line_number": line_num,
                    "raw_line": line,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing audit log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _parse_audit_data(data):
    """
    Parse key-value pairs from audit log data.
    
    Args:
        data (str): Audit log data string
        
    Returns:
        dict: Parsed key-value pairs
    """
    parsed = {}
    
    # Pattern for key=value pairs, handling quoted values
    kv_pattern = re.compile(r'(\w+)=(?:"([^"]*)"|([^\s]+))')
    
    for match in kv_pattern.finditer(data):
        key = match.group(1)
        value = match.group(2) if match.group(2) is not None else match.group(3)
        parsed[key] = value
    
    return parsed


def _analyze_audit_record(record_type, parsed_data):
    """
    Analyze audit record for categorization and security assessment.
    
    Args:
        record_type (str): Audit record type
        parsed_data (dict): Parsed audit data
        
    Returns:
        dict: Analysis results
    """
    analysis = {
        "event_category": "unknown",
        "security_level": "low",
        "user_info": {},
        "process_info": {},
        "file_info": {},
        "network_info": {},
        "syscall_info": {},
        "summary": ""
    }
    
    # Categorize based on record type
    auth_types = ['USER_AUTH', 'USER_LOGIN', 'USER_LOGOUT', 'CRED_ACQ', 'CRED_DISP']
    file_types = ['PATH', 'SYSCALL', 'CWD']
    process_types = ['EXECVE', 'PROCTITLE', 'USER_CMD']
    network_types = ['SOCKADDR', 'NETFILTER_CFG']
    config_types = ['CONFIG_CHANGE', 'DAEMON_START', 'DAEMON_END']
    
    if record_type in auth_types:
        analysis["event_category"] = "authentication"
        analysis["security_level"] = "medium"
    elif record_type in file_types:
        analysis["event_category"] = "file_access"
    elif record_type in process_types:
        analysis["event_category"] = "process"
    elif record_type in network_types:
        analysis["event_category"] = "network"
        analysis["security_level"] = "medium"
    elif record_type in config_types:
        analysis["event_category"] = "configuration"
        analysis["security_level"] = "high"
    
    # Extract user information
    user_fields = ['uid', 'auid', 'euid', 'suid', 'fsuid', 'gid', 'egid', 'sgid', 'fsgid']
    for field in user_fields:
        if field in parsed_data:
            analysis["user_info"][field] = parsed_data[field]
    
    # Extract process information
    process_fields = ['pid', 'ppid', 'comm', 'exe', 'cmdline']
    for field in process_fields:
        if field in parsed_data:
            analysis["process_info"][field] = parsed_data[field]
    
    # Extract file information
    file_fields = ['name', 'cwd', 'item', 'inode', 'dev', 'mode', 'ouid', 'ogid']
    for field in file_fields:
        if field in parsed_data:
            analysis["file_info"][field] = parsed_data[field]
    
    # Extract network information
    network_fields = ['addr', 'port', 'family', 'type', 'protocol']
    for field in network_fields:
        if field in parsed_data:
            analysis["network_info"][field] = parsed_data[field]
    
    # Extract syscall information
    syscall_fields = ['syscall', 'success', 'exit', 'a0', 'a1', 'a2', 'a3']
    for field in syscall_fields:
        if field in parsed_data:
            analysis["syscall_info"][field] = parsed_data[field]
    
    # Assess security level based on content
    if 'root' in str(parsed_data.get('uid', '')) or parsed_data.get('auid') == '0':
        analysis["security_level"] = "high"
    
    if parsed_data.get('success') == 'no':
        analysis["security_level"] = "medium"
    
    # Generate summary
    analysis["summary"] = _generate_summary(record_type, parsed_data, analysis)
    
    return analysis


def _generate_summary(record_type, parsed_data, analysis):
    """
    Generate human-readable summary of audit event.
    
    Args:
        record_type (str): Audit record type
        parsed_data (dict): Parsed audit data
        analysis (dict): Analysis results
        
    Returns:
        str: Event summary
    """
    if record_type == 'SYSCALL':
        syscall = parsed_data.get('syscall', 'unknown')
        success = parsed_data.get('success', 'unknown')
        return f"System call {syscall} ({'successful' if success == 'yes' else 'failed'})"
    
    elif record_type == 'EXECVE':
        comm = parsed_data.get('comm', 'unknown')
        return f"Process execution: {comm}"
    
    elif record_type == 'PATH':
        name = parsed_data.get('name', 'unknown')
        return f"File access: {name}"
    
    elif record_type in ['USER_AUTH', 'USER_LOGIN']:
        uid = parsed_data.get('uid', 'unknown')
        return f"User authentication event for UID {uid}"
    
    elif record_type == 'USER_CMD':
        cmd = parsed_data.get('cmd', 'unknown')
        return f"User command executed: {cmd}"
    
    else:
        return f"Audit event: {record_type}"


def _update_statistics(result, entry, analysis):
    """
    Update statistics based on parsed entry.
    
    Args:
        result (dict): Result dictionary to update
        entry (dict): Parsed entry
        analysis (dict): Analysis results
    """
    stats = result["statistics"]
    
    # Update security event counts
    category = analysis["event_category"]
    if category == "authentication":
        stats["security_events"]["authentication_events"] += 1
    elif category == "file_access":
        stats["security_events"]["file_access_events"] += 1
    elif category == "process":
        stats["security_events"]["process_events"] += 1
    elif category == "network":
        stats["security_events"]["network_events"] += 1
    elif category == "configuration":
        stats["security_events"]["configuration_changes"] += 1
    
    # Track users
    user_info = analysis["user_info"]
    for field, value in user_info.items():
        if value and value != '4294967295':  # Exclude invalid UIDs
            key = f"{field}_{value}"
            if key in stats["users"]:
                stats["users"][key] += 1
            else:
                stats["users"][key] = 1
    
    # Track processes
    process_info = analysis["process_info"]
    if 'comm' in process_info:
        comm = process_info['comm']
        if comm in stats["processes"]:
            stats["processes"][comm] += 1
        else:
            stats["processes"][comm] = 1
    
    # Track files
    file_info = analysis["file_info"]
    if 'name' in file_info:
        name = file_info['name']
        if name in stats["files_accessed"]:
            stats["files_accessed"][name] += 1
        else:
            stats["files_accessed"][name] = 1
    
    # Track syscalls
    syscall_info = analysis["syscall_info"]
    if 'syscall' in syscall_info:
        syscall = syscall_info['syscall']
        if syscall in stats["syscalls"]:
            stats["syscalls"][syscall] += 1
        else:
            stats["syscalls"][syscall] = 1
    
    # Detect privilege escalations
    if (user_info.get('uid') == '0' or user_info.get('euid') == '0' or
        'sudo' in str(process_info.get('comm', '')).lower()):
        stats["security_events"]["privilege_escalations"] += 1
    
    # Track suspicious activities
    if analysis["security_level"] == "high":
        stats["security_events"]["suspicious_activities"].append({
            "timestamp": entry["datetime"],
            "record_type": entry["record_type"],
            "summary": analysis["summary"],
            "user_info": user_info,
            "process_info": process_info
        })