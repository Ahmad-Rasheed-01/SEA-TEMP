"""Authentication log parser for structured log analysis.

This module parses /var/log/auth.log entries into structured format
for security and authentication analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_auth_log(log_path):
    """
    Parse authentication log entries into structured format.
    
    Args:
        log_path (str): Path to the auth.log file
        
    Returns:
        dict: Structured auth log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "auth",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "successful_logins": 0,
            "failed_logins": 0,
            "sudo_commands": 0,
            "ssh_connections": 0,
            "users": {},
            "source_ips": {},
            "auth_methods": {},
            "security_events": {
                "brute_force_attempts": 0,
                "privilege_escalations": 0,
                "account_lockouts": 0,
                "suspicious_activities": []
            }
        }
    }
    
    # Auth log pattern: RFC 3339 timestamp hostname service[pid]: message
    auth_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2})\s+(\S+)\s+(\w+)(?:\[(\d+)\])?:\s*(.*)$')
    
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
                    
            match = auth_pattern.match(line)
            if match:
                timestamp_str, hostname, service, pid, message = match.groups()
                
                # Convert RFC 3339 timestamp to Unix timestamp
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    unix_timestamp = int(dt.timestamp())
                except ValueError:
                    unix_timestamp = None
                
                # Analyze the authentication message
                analysis = _analyze_auth_message(service, message)
                
                entry = {
                    "file_line_number": file_line_num,
                    "source_file": file_path,
                        "timestamp": unix_timestamp,
                        "hostname": hostname,
                        "service": service,
                        "pid": int(pid) if pid else None,
                        "message": message,
                        "event_type": analysis["event_type"],
                        "auth_result": analysis["auth_result"],
                        "username": analysis["username"],
                        "source_ip": analysis["source_ip"],
                        "auth_method": analysis["auth_method"],
                        "command": analysis["command"],
                        "session_info": analysis["session_info"],
                        "security_level": analysis["security_level"],
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                # Track authentication results
                if analysis["event_type"] == "login":
                    if analysis["auth_result"] == "success":
                        result["statistics"]["successful_logins"] += 1
                    elif analysis["auth_result"] == "failure":
                        result["statistics"]["failed_logins"] += 1
                
                # Track sudo commands
                if analysis["event_type"] == "sudo":
                    result["statistics"]["sudo_commands"] += 1
                    if analysis["auth_result"] == "success":
                        result["statistics"]["security_events"]["privilege_escalations"] += 1
                
                # Track SSH connections
                if service == "sshd" and "connection" in analysis["event_type"]:
                    result["statistics"]["ssh_connections"] += 1
                
                # Track users
                if analysis["username"]:
                    username = analysis["username"]
                    if username in result["statistics"]["users"]:
                        result["statistics"]["users"][username] += 1
                    else:
                        result["statistics"]["users"][username] = 1
                
                # Track source IPs
                if analysis["source_ip"]:
                    ip = analysis["source_ip"]
                    if ip in result["statistics"]["source_ips"]:
                        result["statistics"]["source_ips"][ip] += 1
                    else:
                        result["statistics"]["source_ips"][ip] = 1
                
                # Track authentication methods
                if analysis["auth_method"]:
                    method = analysis["auth_method"]
                    if method in result["statistics"]["auth_methods"]:
                        result["statistics"]["auth_methods"][method] += 1
                    else:
                        result["statistics"]["auth_methods"][method] = 1
                
                # Track security events
                if analysis["security_level"] == "high":
                    result["statistics"]["security_events"]["suspicious_activities"].append({
                        "timestamp": unix_timestamp,
                        "event": analysis["event_type"],
                        "username": analysis["username"],
                        "source_ip": analysis["source_ip"],
                        "message": message[:100]  # First 100 chars
                    })
                
                # Detect brute force attempts (multiple failed logins)
                if (analysis["event_type"] == "login" and 
                    analysis["auth_result"] == "failure" and
                    "invalid" in message.lower()):
                    result["statistics"]["security_events"]["brute_force_attempts"] += 1
                        
            else:
                # Handle malformed lines
                entry = {
                    "source_file": file_path,
                    "timestamp": None,
                    "hostname": None,
                    "service": "unknown",
                    "pid": None,
                    "message": line,
                    "event_type": "unknown",
                    "auth_result": "unknown",
                    "username": None,
                    "source_ip": None,
                    "auth_method": None,
                    "command": None,
                    "session_info": None,
                    "security_level": "low",
                    "file_line_number": file_line_num,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing auth log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _analyze_auth_message(service, message):
    """
    Analyze authentication message content for categorization.
    
    Args:
        service (str): Service name (e.g., sshd, sudo, login)
        message (str): Authentication message
        
    Returns:
        dict: Analysis results
    """
    message_lower = message.lower()
    
    analysis = {
        "event_type": "unknown",
        "auth_result": "unknown",
        "username": None,
        "source_ip": None,
        "auth_method": None,
        "command": None,
        "session_info": None,
        "security_level": "low"
    }
    
    # Determine event type based on service and message content
    if service == "sshd":
        if "accepted" in message_lower:
            analysis["event_type"] = "login"
            analysis["auth_result"] = "success"
        elif "failed" in message_lower or "invalid" in message_lower:
            analysis["event_type"] = "login"
            analysis["auth_result"] = "failure"
            analysis["security_level"] = "medium"
        elif "connection" in message_lower:
            analysis["event_type"] = "connection"
        elif "disconnected" in message_lower:
            analysis["event_type"] = "disconnection"
    elif service == "sudo":
        analysis["event_type"] = "sudo"
        if "command" in message_lower:
            analysis["auth_result"] = "success"
        elif "incorrect password" in message_lower:
            analysis["auth_result"] = "failure"
            analysis["security_level"] = "medium"
    elif service in ["login", "gdm", "lightdm"]:
        analysis["event_type"] = "login"
        if "session opened" in message_lower:
            analysis["auth_result"] = "success"
        elif "authentication failure" in message_lower:
            analysis["auth_result"] = "failure"
            analysis["security_level"] = "medium"
    
    # Extract username
    username_patterns = [
        r'user\s+(\w+)',
        r'for\s+(\w+)\s+from',
        r'for\s+(\w+)$',
        r'(\w+)\s*:\s*command',
        r'session opened for user (\w+)',
        r'invalid user (\w+)'
    ]
    
    for pattern in username_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["username"] = match.group(1)
            break
    
    # Extract source IP
    ip_patterns = [
        r'from\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})',
        r'rhost=([\d\.]+)',
        r'\[(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\]'
    ]
    
    for pattern in ip_patterns:
        match = re.search(pattern, message)
        if match:
            analysis["source_ip"] = match.group(1)
            break
    
    # Extract authentication method
    if "password" in message_lower:
        analysis["auth_method"] = "password"
    elif "publickey" in message_lower or "key" in message_lower:
        analysis["auth_method"] = "publickey"
    elif "keyboard-interactive" in message_lower:
        analysis["auth_method"] = "keyboard-interactive"
    elif "gssapi" in message_lower:
        analysis["auth_method"] = "gssapi"
    
    # Extract command (for sudo)
    if service == "sudo" and "command" in message_lower:
        command_match = re.search(r'command=(.+)$', message, re.IGNORECASE)
        if command_match:
            analysis["command"] = command_match.group(1).strip()
    
    # Extract session information
    if "session" in message_lower:
        session_match = re.search(r'session\s+(\w+)', message, re.IGNORECASE)
        if session_match:
            analysis["session_info"] = session_match.group(1)
    
    # Determine security level
    high_risk_indicators = [
        "root", "administrator", "admin", "brute force", "attack",
        "multiple failures", "account locked", "suspicious"
    ]
    
    if any(indicator in message_lower for indicator in high_risk_indicators):
        analysis["security_level"] = "high"
    elif analysis["auth_result"] == "failure":
        analysis["security_level"] = "medium"
    
    return analysis