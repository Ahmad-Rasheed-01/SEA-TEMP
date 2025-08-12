"""Kernel log parser for structured log analysis.

This module parses /var/log/kern.log entries into structured format
for system-level forensic analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_kern_log(log_path):
    """
    Parse kernel log entries into structured format.
    
    Args:
        log_path (str): Path to the kern.log file
        
    Returns:
        dict: Structured kernel log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "kern_log",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "subsystems": {},
            "log_levels": {},
            "hardware_events": 0,
            "network_events": 0,
            "filesystem_events": 0,
            "security_events": 0
        }
    }
    
    # Kernel log pattern: RFC 3339 timestamp hostname kernel: message
    # Example: 2026-08-06T00:54:23.173451+05:00 kali kernel: Linux version 6.12.33+kali-amd64
    kern_pattern = re.compile(
        r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2})\s+'
        r'([\w\-\.]+)\s+'
        r'kernel:\s*'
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
                    
            match = kern_pattern.match(line)
            if match:
                timestamp_str, hostname, message = match.groups()
                
                # Parse RFC 3339 timestamp and convert to Unix format
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    timestamp = int(dt.timestamp())
                except ValueError:
                    timestamp = None
                
                # Extract subsystem and log level
                subsystem, log_level = _extract_kernel_info(message)
                
                # Categorize event type
                event_type = _categorize_kernel_event(message)
                
                entry = {
                    "source_file": file_path,
                    "timestamp": timestamp,
                    "hostname": hostname,
                    "subsystem": subsystem,
                    "log_level": log_level,
                    "event_type": event_type,
                    "message": message
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                if subsystem in result["statistics"]["subsystems"]:
                    result["statistics"]["subsystems"][subsystem] += 1
                else:
                    result["statistics"]["subsystems"][subsystem] = 1
                    
                if log_level in result["statistics"]["log_levels"]:
                    result["statistics"]["log_levels"][log_level] += 1
                else:
                    result["statistics"]["log_levels"][log_level] = 1
                    
                # Count event types
                if event_type in ['hardware', 'usb', 'pci', 'acpi']:
                    result["statistics"]["hardware_events"] += 1
                elif event_type in ['network', 'iptables', 'netfilter']:
                    result["statistics"]["network_events"] += 1
                elif event_type in ['filesystem', 'ext4', 'mount']:
                    result["statistics"]["filesystem_events"] += 1
                elif event_type in ['security', 'selinux', 'apparmor']:
                    result["statistics"]["security_events"] += 1
                        
            else:
                # Handle malformed lines
                entry = {
                    "source_file": file_path,
                    "timestamp": None,
                    "hostname": None,
                    "subsystem": "unknown",
                    "log_level": "unknown",
                    "event_type": "unknown",
                    "message": line,
                    "line_number": global_line_num,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing kern.log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _extract_kernel_info(message):
    """
    Extract subsystem and log level from kernel message.
    
    Args:
        message (str): Kernel log message
        
    Returns:
        tuple: (subsystem, log_level)
    """
    # Common kernel subsystems
    subsystems = [
        'usb', 'pci', 'acpi', 'ext4', 'btrfs', 'xfs', 'nfs',
        'iptables', 'netfilter', 'tcp', 'udp', 'ipv4', 'ipv6',
        'selinux', 'apparmor', 'audit', 'systemd', 'dbus',
        'bluetooth', 'wifi', 'ethernet', 'sound', 'alsa'
    ]
    
    message_lower = message.lower()
    
    # Find subsystem
    subsystem = "kernel"
    for sub in subsystems:
        if sub in message_lower:
            subsystem = sub
            break
    
    # Determine log level
    if any(keyword in message_lower for keyword in ['error', 'failed', 'failure', 'critical', 'fatal', 'panic']):
        log_level = 'error'
    elif any(keyword in message_lower for keyword in ['warning', 'warn']):
        log_level = 'warning'
    elif any(keyword in message_lower for keyword in ['info', 'notice']):
        log_level = 'info'
    elif any(keyword in message_lower for keyword in ['debug']):
        log_level = 'debug'
    else:
        log_level = 'info'  # Default
    
    return subsystem, log_level


def _categorize_kernel_event(message):
    """
    Categorize kernel event type.
    
    Args:
        message (str): Kernel log message
        
    Returns:
        str: Event category
    """
    message_lower = message.lower()
    
    if any(keyword in message_lower for keyword in ['usb', 'pci', 'acpi', 'hardware', 'device']):
        return 'hardware'
    elif any(keyword in message_lower for keyword in ['network', 'iptables', 'netfilter', 'tcp', 'udp', 'ip']):
        return 'network'
    elif any(keyword in message_lower for keyword in ['ext4', 'btrfs', 'xfs', 'mount', 'filesystem', 'disk']):
        return 'filesystem'
    elif any(keyword in message_lower for keyword in ['selinux', 'apparmor', 'audit', 'security']):
        return 'security'
    elif any(keyword in message_lower for keyword in ['memory', 'oom', 'swap']):
        return 'memory'
    elif any(keyword in message_lower for keyword in ['process', 'task', 'pid']):
        return 'process'
    else:
        return 'general'