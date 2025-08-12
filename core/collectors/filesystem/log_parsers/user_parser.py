"""User log parser for structured log analysis.

This module parses /var/log/user.log entries into structured format
for user activity and session analysis.
"""

import re
import os
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_user_log(log_path):
    """
    Parse user log entries into structured format.
    
    Args:
        log_path (str): Path to the user.log file
        
    Returns:
        dict: Structured user log data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "user",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "user_sessions": {},
            "user_activities": {},
            "applications_used": {},
            "login_events": 0,
            "logout_events": 0,
            "application_launches": 0,
            "system_interactions": 0,
            "error_events": 0,
            "warning_events": 0,
            "time_range": {
                "start": None,
                "end": None
            },
            "user_behavior": {
                "most_active_users": {},
                "peak_activity_hours": {},
                "session_durations": [],
                "application_usage_patterns": {}
            }
        }
    }
    
    # User log pattern: RFC 3339 timestamp hostname service[pid]: message
    user_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+[+-]\d{2}:\d{2})\s+(\S+)\s+(\w+)(?:\[(\d+)\])?:\s*(.*)$')
    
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
                    
            match = user_pattern.match(line)
            if match:
                timestamp_str, hostname, service, pid, message = match.groups()
                
                # Convert RFC 3339 timestamp to Unix format
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    unix_timestamp = int(dt.timestamp())
                except:
                    unix_timestamp = None
                
                # Analyze the user message
                analysis = _analyze_user_message(service, message)
                
                entry = {
                    "source_file": file_path,
                    "timestamp": unix_timestamp,
                    "hostname": hostname,
                    "service": service,
                    "pid": int(pid) if pid else None,
                    "message": message,
                    "event_type": analysis["event_type"],
                    "username": analysis["username"],
                    "session_id": analysis["session_id"],
                    "application": analysis["application"],
                    "activity_type": analysis["activity_type"],
                    "log_level": analysis["log_level"],
                    "user_action": analysis["user_action"],
                    "system_resource": analysis["system_resource"]
                }
                
                result["entries"].append(entry)
                
                # Update statistics
                result["statistics"]["total_entries"] += 1
                
                # Track time range
                try:
                    # Parse RFC 3339 timestamp for time tracking
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    timestamp_epoch = dt.timestamp()
                    
                    if (result["statistics"]["time_range"]["start"] is None or 
                        timestamp_epoch < result["statistics"]["time_range"]["start"]):
                        result["statistics"]["time_range"]["start"] = timestamp_epoch
                    
                    if (result["statistics"]["time_range"]["end"] is None or 
                        timestamp_epoch > result["statistics"]["time_range"]["end"]):
                        result["statistics"]["time_range"]["end"] = timestamp_epoch
                    
                    # Track peak activity hours
                    hour = dt.hour
                    if hour in result["statistics"]["user_behavior"]["peak_activity_hours"]:
                        result["statistics"]["user_behavior"]["peak_activity_hours"][hour] += 1
                    else:
                        result["statistics"]["user_behavior"]["peak_activity_hours"][hour] = 1
                        
                except ValueError:
                    pass
                
                # Update category-specific statistics
                _update_user_statistics(result, entry, analysis)
                        
            else:
                # Handle malformed lines
                entry = {
                    "source_file": file_path,
                    "file_line_number": file_line_num,
                    "timestamp": None,
                    "hostname": None,
                    "pid": None,
                    "service": "unknown",
                    "message": line,
                    "event_type": "unknown",
                    "username": None,
                    "session_id": None,
                    "application": None,
                    "activity_type": "unknown",
                    "log_level": "info",
                    "user_action": None,
                    "system_resource": None,
                    "parse_error": "malformed_line"
                }
                result["entries"].append(entry)
                result["statistics"]["total_entries"] += 1
                    
    except Exception as e:
        logger.error(f"Error parsing user log: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _analyze_user_message(service, message):
    """
    Analyze user message content for categorization.
    
    Args:
        service (str): Service name
        message (str): User log message
        
    Returns:
        dict: Analysis results
    """
    message_lower = message.lower()
    
    analysis = {
        "event_type": "unknown",
        "username": None,
        "session_id": None,
        "application": None,
        "activity_type": "unknown",
        "log_level": "info",
        "user_action": None,
        "system_resource": None
    }
    
    # Determine log level
    if any(keyword in message_lower for keyword in ['error', 'failed', 'failure', 'critical']):
        analysis["log_level"] = "error"
    elif any(keyword in message_lower for keyword in ['warning', 'warn']):
        analysis["log_level"] = "warning"
    elif any(keyword in message_lower for keyword in ['debug']):
        analysis["log_level"] = "debug"
    
    # Determine event type based on service and message content
    if service in ['gdm', 'lightdm', 'sddm', 'login']:
        if "session opened" in message_lower or "login" in message_lower:
            analysis["event_type"] = "login"
        elif "session closed" in message_lower or "logout" in message_lower:
            analysis["event_type"] = "logout"
        else:
            analysis["event_type"] = "session_management"
    elif service in ['dbus', 'dbus-daemon']:
        analysis["event_type"] = "system_communication"
    elif service in ['pulseaudio', 'alsa']:
        analysis["event_type"] = "audio_system"
    elif service in ['xorg', 'wayland', 'x11']:
        analysis["event_type"] = "display_system"
    elif service in ['systemd', 'systemd-user']:
        analysis["event_type"] = "system_service"
    else:
        # Try to determine from message content
        if any(keyword in message_lower for keyword in ['started', 'launched', 'opened']):
            analysis["event_type"] = "application_start"
        elif any(keyword in message_lower for keyword in ['stopped', 'closed', 'terminated']):
            analysis["event_type"] = "application_stop"
        elif any(keyword in message_lower for keyword in ['connected', 'disconnected']):
            analysis["event_type"] = "connection"
    
    # Extract username
    username_patterns = [
        r'user\s+(\w+)',
        r'for\s+(\w+)',
        r'session opened for user (\w+)',
        r'(\w+)\s*:\s*session',
        r'uid=(\d+)\((\w+)\)'
    ]
    
    for pattern in username_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            # Handle different capture groups
            if len(match.groups()) > 1 and match.group(2):
                analysis["username"] = match.group(2)  # For uid=123(username) pattern
            else:
                analysis["username"] = match.group(1)
            break
    
    # Extract session ID
    session_patterns = [
        r'session\s+(\w+)',
        r'session-id\s*=\s*(\w+)',
        r'sid\s*=\s*(\w+)'
    ]
    
    for pattern in session_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["session_id"] = match.group(1)
            break
    
    # Extract application name
    app_patterns = [
        r'started\s+([\w\-\.]+)',
        r'launched\s+([\w\-\.]+)',
        r'application\s+([\w\-\.]+)',
        r'process\s+([\w\-\.]+)',
        r'([\w\-\.]+)\s+started'
    ]
    
    for pattern in app_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["application"] = match.group(1)
            break
    
    # Determine activity type
    if any(keyword in message_lower for keyword in ['login', 'authentication', 'auth']):
        analysis["activity_type"] = "authentication"
    elif any(keyword in message_lower for keyword in ['file', 'directory', 'folder']):
        analysis["activity_type"] = "file_system"
    elif any(keyword in message_lower for keyword in ['network', 'connection', 'socket']):
        analysis["activity_type"] = "network"
    elif any(keyword in message_lower for keyword in ['audio', 'sound', 'volume']):
        analysis["activity_type"] = "multimedia"
    elif any(keyword in message_lower for keyword in ['display', 'screen', 'monitor']):
        analysis["activity_type"] = "display"
    elif any(keyword in message_lower for keyword in ['process', 'service', 'daemon']):
        analysis["activity_type"] = "process_management"
    
    # Extract user action
    action_patterns = [
        r'(started|stopped|opened|closed|launched|terminated|connected|disconnected)',
        r'(login|logout|authentication|authorized|denied)'
    ]
    
    for pattern in action_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["user_action"] = match.group(1).lower()
            break
    
    # Extract system resource
    resource_patterns = [
        r'device\s+([\w\-\/]+)',
        r'interface\s+(\w+)',
        r'port\s+(\d+)',
        r'file\s+([\w\-\/\.]+)',
        r'service\s+([\w\-\.]+)'
    ]
    
    for pattern in resource_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            analysis["system_resource"] = match.group(1)
            break
    
    return analysis


def _update_user_statistics(result, entry, analysis):
    """
    Update user-specific statistics based on parsed entry.
    
    Args:
        result (dict): Result dictionary to update
        entry (dict): Parsed entry
        analysis (dict): Analysis results
    """
    stats = result["statistics"]
    
    # Update event type counts
    event_type = analysis["event_type"]
    if event_type == "login":
        stats["login_events"] += 1
    elif event_type == "logout":
        stats["logout_events"] += 1
    elif event_type in ["application_start", "application_stop"]:
        stats["application_launches"] += 1
    else:
        stats["system_interactions"] += 1
    
    # Update log level counts
    if analysis["log_level"] == "error":
        stats["error_events"] += 1
    elif analysis["log_level"] == "warning":
        stats["warning_events"] += 1
    
    # Track user sessions
    username = analysis["username"]
    if username:
        if username in stats["user_sessions"]:
            stats["user_sessions"][username] += 1
        else:
            stats["user_sessions"][username] = 1
        
        # Track most active users
        if username in stats["user_behavior"]["most_active_users"]:
            stats["user_behavior"]["most_active_users"][username] += 1
        else:
            stats["user_behavior"]["most_active_users"][username] = 1
    
    # Track user activities
    activity_type = analysis["activity_type"]
    if activity_type != "unknown":
        if activity_type in stats["user_activities"]:
            stats["user_activities"][activity_type] += 1
        else:
            stats["user_activities"][activity_type] = 1
    
    # Track applications used
    application = analysis["application"]
    if application:
        if application in stats["applications_used"]:
            stats["applications_used"][application] += 1
        else:
            stats["applications_used"][application] = 1
        
        # Track application usage patterns
        if application in stats["user_behavior"]["application_usage_patterns"]:
            stats["user_behavior"]["application_usage_patterns"][application] += 1
        else:
            stats["user_behavior"]["application_usage_patterns"][application] = 1