"""Syslog parser for structured log analysis.

This module parses /var/log/syslog entries into structured format
for forensic analysis and investigation purposes.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_syslog(log_path):
    """
    Parse syslog entries into structured format.
    
    Args:
        log_path (str): Path to the syslog file
        
    Returns:
        dict: Structured syslog data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "syslog",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "error_entries": 0,
            "warning_entries": 0,
            "info_entries": 0,
            "debug_entries": 0,
            "services": {},
            "hosts": set()
        }
    }
    
    # Syslog patterns: support both traditional and RFC 3339 formats
    # Traditional: Mar 10 10:14:04 hostname service[pid]: message
    # RFC 3339: 2026-08-06T00:54:23.173219+05:00 hostname service[pid]: message
    traditional_pattern = re.compile(
        r'^(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+'
        r'([\w\-\.]+)\s+'
        r'([^\[\s:]+)(?:\[(\d+)\])?:\s*'
        r'(.*)$'
    )
    
    rfc3339_pattern = re.compile(
        r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2})\s+'
        r'([\w\-\.]+)\s+'
        r'([^\[\s:]+)(?:\[(\d+)\])?:\s*'
        r'(.*)$'
    )
    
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
                    
            # Try RFC 3339 pattern first, then traditional pattern
            match = rfc3339_pattern.match(line)
            timestamp_format = "rfc3339"
            
            if not match:
                match = traditional_pattern.match(line)
                timestamp_format = "traditional"
            
            if match:
                timestamp_str, hostname, service, pid, message = match.groups()
                
                # Parse timestamp based on format and convert to Unix timestamp
                try:
                    if timestamp_format == "rfc3339":
                        # Parse RFC 3339 timestamp directly
                        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                        timestamp = int(dt.timestamp())
                    else:
                        # Parse traditional syslog timestamp (assuming current year)
                        current_year = datetime.now().year
                        dt = datetime.strptime(f"{current_year} {timestamp_str}", "%Y %b %d %H:%M:%S")
                        timestamp = int(dt.timestamp())
                except ValueError:
                    timestamp = None
                
                # Determine log level
                log_level = _determine_log_level(message)
                
                entry = {
                    "source_file": file_path,
                    "timestamp": timestamp,
                    "hostname": hostname,
                    "service": service,
                    "pid": int(pid) if pid else None,
                    "message": message,
                    "log_level": log_level
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                result["statistics"][f"{log_level}_entries"] += 1
                result["statistics"]["hosts"].add(hostname)
                
                if service in result["statistics"]["services"]:
                    result["statistics"]["services"][service] += 1
                else:
                    result["statistics"]["services"][service] = 1
                        
            else:
                # Handle malformed lines
                entry = {
                    "timestamp": None,
                    "hostname": None,
                    "service": "unknown",
                    "pid": None,
                    "message": line,
                    "log_level": "unknown",
                    "line_number": global_line_num,
                    "raw_line": line,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing syslog: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    # Convert sets to lists for JSON serialization
    result["statistics"]["hosts"] = list(result["statistics"]["hosts"])
    
    return result


def _determine_log_level(message):
    """
    Determine log level based on message content.
    
    Args:
        message (str): Log message
        
    Returns:
        str: Log level (error, warning, info, debug)
    """
    message_lower = message.lower()
    
    if any(keyword in message_lower for keyword in ['error', 'failed', 'failure', 'critical', 'fatal']):
        return 'error'
    elif any(keyword in message_lower for keyword in ['warning', 'warn', 'deprecated']):
        return 'warning'
    elif any(keyword in message_lower for keyword in ['debug', 'trace']):
        return 'debug'
    else:
        return 'info'