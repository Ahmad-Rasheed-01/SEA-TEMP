"""Boot log parser for structured log analysis.

This module parses /var/log/boot.log entries into structured format
for system boot sequence analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_boot_log(log_path):
    """
    Parse boot log entries into structured format.
    
    Args:
        log_path (str): Path to the boot.log file
        
    Returns:
        dict: Structured boot log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "boot",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "boot_stages": {},
            "services_started": [],
            "services_failed": [],
            "successful_operations": 0,
            "failed_operations": 0,
            "warnings": 0,
            "boot_duration_events": []
        }
    }
    
    # Boot log patterns
    # Pattern for systemd-style boot messages
    systemd_pattern = re.compile(r'^\[\s*(OK|FAILED|WARN)\s*\]\s*(.*)$')
    # Pattern for traditional init-style messages
    init_pattern = re.compile(r'^(.*)\s+\[\s*(OK|FAILED|WARN)\s*\]\s*$')
    # Pattern for timestamped messages
    timestamp_pattern = re.compile(r'^(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+(.*)$')
    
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
                    
            entry = {
                "source_file": file_path,
                "timestamp": None,
                "status": "unknown",
                "service": None,
                "message": line,
                "boot_stage": "unknown",
                "operation_type": "unknown"
            }
            
            # Try to parse different formats
            parsed = False
            
            # Check for systemd-style messages
            systemd_match = systemd_pattern.match(line)
            if systemd_match:
                status, message = systemd_match.groups()
                entry["status"] = status.lower()
                entry["message"] = message.strip()
                parsed = True
            
            # Check for init-style messages
            if not parsed:
                init_match = init_pattern.match(line)
                if init_match:
                    message, status = init_match.groups()
                    entry["status"] = status.lower()
                    entry["message"] = message.strip()
                    parsed = True
            
            # Check for timestamped messages
            timestamp_match = timestamp_pattern.match(line)
            if timestamp_match:
                timestamp_str, remaining_message = timestamp_match.groups()
                # Convert timestamp to Unix format
                try:
                    current_year = datetime.now().year
                    full_timestamp = f"{current_year} {timestamp_str}"
                    dt = datetime.strptime(full_timestamp, "%Y %b %d %H:%M:%S")
                    entry["timestamp"] = int(dt.timestamp())
                except:
                    entry["timestamp"] = None
                if not parsed:
                    entry["message"] = remaining_message.strip()
            
            # Analyze the message content
            analysis = _analyze_boot_message(entry["message"])
            entry["service"] = analysis["service"]
            entry["boot_stage"] = analysis["boot_stage"]
            entry["operation_type"] = analysis["operation_type"]
            
            result["entries"].append(entry)
            
            # Update statistics
            result["statistics"]["total_entries"] += 1
            
            # Track boot stages
            stage = entry["boot_stage"]
            if stage in result["statistics"]["boot_stages"]:
                result["statistics"]["boot_stages"][stage] += 1
            else:
                result["statistics"]["boot_stages"][stage] = 1
            
            # Track service operations
            if entry["service"] and entry["operation_type"] == "service_start":
                if entry["status"] == "ok":
                    result["statistics"]["services_started"].append(entry["service"])
                    result["statistics"]["successful_operations"] += 1
                elif entry["status"] == "failed":
                    result["statistics"]["services_failed"].append(entry["service"])
                    result["statistics"]["failed_operations"] += 1
            elif entry["status"] == "ok":
                result["statistics"]["successful_operations"] += 1
            elif entry["status"] == "failed":
                result["statistics"]["failed_operations"] += 1
            elif entry["status"] == "warn":
                result["statistics"]["warnings"] += 1
                
                # Track boot duration events
                if "started" in entry["message"].lower() or "finished" in entry["message"].lower():
                    result["statistics"]["boot_duration_events"].append({
                        "timestamp": entry["timestamp"],
                        "event": entry["message"][:100],  # First 100 chars
                        "service": entry["service"]
                    })
                    
    except Exception as e:
        logger.error(f"Error parsing boot log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _analyze_boot_message(message):
    """
    Analyze boot message content for categorization.
    
    Args:
        message (str): Boot log message
        
    Returns:
        dict: Analysis results
    """
    message_lower = message.lower()
    
    analysis = {
        "service": None,
        "boot_stage": "unknown",
        "operation_type": "unknown"
    }
    
    # Extract service name
    service_patterns = [
        r'starting\s+([\w\-\.]+)',
        r'started\s+([\w\-\.]+)',
        r'stopping\s+([\w\-\.]+)',
        r'stopped\s+([\w\-\.]+)',
        r'([\w\-\.]+)\s+service',
        r'([\w\-\.]+)\.service'
    ]
    
    for pattern in service_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["service"] = match.group(1)
            break
    
    # Determine boot stage
    if any(keyword in message_lower for keyword in ['kernel', 'initramfs', 'initrd']):
        analysis["boot_stage"] = "kernel"
    elif any(keyword in message_lower for keyword in ['systemd', 'init']):
        analysis["boot_stage"] = "init"
    elif any(keyword in message_lower for keyword in ['mount', 'filesystem', 'fsck']):
        analysis["boot_stage"] = "filesystem"
    elif any(keyword in message_lower for keyword in ['network', 'dhcp', 'interface']):
        analysis["boot_stage"] = "network"
    elif any(keyword in message_lower for keyword in ['login', 'getty', 'display']):
        analysis["boot_stage"] = "userspace"
    elif any(keyword in message_lower for keyword in ['hardware', 'device', 'driver']):
        analysis["boot_stage"] = "hardware"
    
    # Determine operation type
    if any(keyword in message_lower for keyword in ['starting', 'started']):
        analysis["operation_type"] = "service_start"
    elif any(keyword in message_lower for keyword in ['stopping', 'stopped']):
        analysis["operation_type"] = "service_stop"
    elif any(keyword in message_lower for keyword in ['mounting', 'mounted']):
        analysis["operation_type"] = "mount"
    elif any(keyword in message_lower for keyword in ['loading', 'loaded']):
        analysis["operation_type"] = "module_load"
    elif any(keyword in message_lower for keyword in ['configuring', 'configured']):
        analysis["operation_type"] = "configuration"
    elif any(keyword in message_lower for keyword in ['checking', 'checked']):
        analysis["operation_type"] = "check"
    
    return analysis