"""DMESG parser for structured log analysis.

This module parses /var/log/dmesg entries into structured format
for boot-time and kernel message analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_dmesg(log_path):
    """
    Parse dmesg entries into structured format.
    
    Args:
        log_path (str): Path to the dmesg file
        
    Returns:
        dict: Structured dmesg data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "dmesg",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "boot_sequence": [],
            "hardware_detected": [],
            "drivers_loaded": [],
            "errors": 0,
            "warnings": 0,
            "subsystems": {}
        }
    }
    
    # DMESG pattern: [timestamp] message or just message
    dmesg_pattern = re.compile(r'^(?:\[\s*(\d+\.\d+)\]\s*)?(.*)$')
    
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
                    
            match = dmesg_pattern.match(line)
            if match:
                timestamp_str, message = match.groups()
                
                # Parse timestamp (seconds since boot) and convert to Unix timestamp
                if timestamp_str:
                    boot_seconds = float(timestamp_str)
                    # Get current time and estimate boot time
                    import time
                    current_time = time.time()
                    # Estimate system uptime from /proc/uptime if available
                    try:
                        with open('/proc/uptime', 'r') as f:
                            uptime = float(f.read().split()[0])
                        boot_time = current_time - uptime
                        timestamp = int(boot_time + boot_seconds)
                    except:
                        # Fallback: use current time minus boot_seconds as approximation
                        timestamp = int(current_time - boot_seconds)
                else:
                    timestamp = None
                
                # Analyze message content
                analysis = _analyze_dmesg_message(message)
                
                entry = {
                    "source_file": file_path,
                    "timestamp": timestamp,
                    "message": message,
                    "log_level": analysis["log_level"],
                    "category": analysis["category"],
                    "subsystem": analysis["subsystem"],
                    "hardware_info": analysis["hardware_info"],
                    "driver_info": analysis["driver_info"]
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                if analysis["log_level"] == "error":
                    result["statistics"]["errors"] += 1
                elif analysis["log_level"] == "warning":
                    result["statistics"]["warnings"] += 1
                
                # Track subsystems
                subsystem = analysis["subsystem"]
                if subsystem in result["statistics"]["subsystems"]:
                    result["statistics"]["subsystems"][subsystem] += 1
                else:
                    result["statistics"]["subsystems"][subsystem] = 1
                    
                    # Track boot sequence events
                    if analysis["category"] == "boot":
                        result["statistics"]["boot_sequence"].append({
                            "timestamp": timestamp,
                            "event": message[:100]  # First 100 chars
                        })
                    
                    # Track hardware detection
                    if analysis["hardware_info"]:
                        result["statistics"]["hardware_detected"].append(analysis["hardware_info"])
                
                # Track driver loading
                if analysis["driver_info"]:
                    result["statistics"]["drivers_loaded"].append(analysis["driver_info"])
                    
            else:
                # Handle malformed lines
                entry = {
                    "source_file": file_path,
                    "timestamp": None,
                    "message": line,
                    "log_level": "unknown",
                    "category": "unknown",
                    "subsystem": "unknown",
                    "hardware_info": None,
                    "driver_info": None,
                    "line_number": global_line_num,
                    "file_line_number": file_line_num,
                    "raw_line": line,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing dmesg: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _analyze_dmesg_message(message):
    """
    Analyze dmesg message content for categorization.
    
    Args:
        message (str): DMESG message
        
    Returns:
        dict: Analysis results
    """
    message_lower = message.lower()
    
    analysis = {
        "log_level": "info",
        "category": "general",
        "subsystem": "kernel",
        "hardware_info": None,
        "driver_info": None
    }
    
    # Determine log level
    if any(keyword in message_lower for keyword in ['error', 'failed', 'failure', 'critical', 'fatal', 'panic', 'oops']):
        analysis["log_level"] = "error"
    elif any(keyword in message_lower for keyword in ['warning', 'warn']):
        analysis["log_level"] = "warning"
    elif any(keyword in message_lower for keyword in ['debug']):
        analysis["log_level"] = "debug"
    
    # Categorize message
    if any(keyword in message_lower for keyword in ['boot', 'init', 'starting', 'loaded']):
        analysis["category"] = "boot"
    elif any(keyword in message_lower for keyword in ['usb', 'pci', 'hardware', 'device']):
        analysis["category"] = "hardware"
    elif any(keyword in message_lower for keyword in ['network', 'eth', 'wlan', 'wifi']):
        analysis["category"] = "network"
    elif any(keyword in message_lower for keyword in ['filesystem', 'mount', 'ext4', 'btrfs']):
        analysis["category"] = "filesystem"
    elif any(keyword in message_lower for keyword in ['memory', 'ram', 'swap']):
        analysis["category"] = "memory"
    
    # Extract subsystem
    subsystems = [
        'usb', 'pci', 'acpi', 'ext4', 'btrfs', 'xfs',
        'bluetooth', 'wifi', 'ethernet', 'sound', 'alsa',
        'systemd', 'udev', 'dbus', 'x11', 'gpu', 'drm'
    ]
    
    for subsystem in subsystems:
        if subsystem in message_lower:
            analysis["subsystem"] = subsystem
            break
    
    # Extract hardware information
    hardware_patterns = [
        r'usb\s+([\d\-\.]+):\s*([^,\n]+)',
        r'pci\s+([\w\d:]+):\s*([^,\n]+)',
        r'([\w\s]+)\s+detected',
        r'found\s+([^,\n]+)'
    ]
    
    for pattern in hardware_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["hardware_info"] = match.group(0)
            break
    
    # Extract driver information
    driver_patterns = [
        r'(\w+)\s+driver\s+(loaded|registered|initialized)',
        r'loading\s+(\w+)\s+driver',
        r'(\w+\.ko)\s+loaded'
    ]
    
    for pattern in driver_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["driver_info"] = match.group(0)
            break
    
    return analysis