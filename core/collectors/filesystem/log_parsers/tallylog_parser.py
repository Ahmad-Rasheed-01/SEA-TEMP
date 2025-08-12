"""Tallylog parser for structured log analysis.

This module parses /var/log/tallylog entries into structured format
for failed login attempt tracking and account security analysis.
"""

import re
import os
import struct
from datetime import datetime
from infrastructure.logging import get_logger
from .log_utils import read_all_log_files, get_log_file_info


def parse_tallylog(log_path):
    """
    Parse tallylog entries into structured format.
    Note: tallylog is typically a binary file that tracks failed login attempts.
    
    Args:
        log_path (str): Path to the tallylog file
        
    Returns:
        dict: Structured tallylog data
    """
    logger = get_logger()
    
    result = {
        "status": "success",
        "log_type": "tallylog",
        "source_path": log_path,
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "users_with_failures": 0,
            "total_failed_attempts": 0,
            "high_risk_users": [],
            "user_failure_counts": {},
            "security_summary": {
                "accounts_at_risk": 0,
                "potential_brute_force": 0,
                "locked_accounts": 0
            }
        }
    }
    
    try:
        if not os.path.exists(log_path):
            result["status"] = "file_not_found"
            return result
        
        # Check if file is empty
        if os.path.getsize(log_path) == 0:
            result["status"] = "empty_file"
            result["message"] = "Tallylog file is empty - no failed login attempts recorded"
            return result
        
        # Try to parse as binary tallylog format first
        try:
            parsed_binary = _parse_binary_tallylog(log_path)
            if parsed_binary:
                result.update(parsed_binary)
                return result
        except Exception as e:
            logger.debug(f"Binary parsing failed, trying text format: {str(e)}")
        
        # Fallback to text-based parsing
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                # Parse text-based tallylog entries
                entry = _parse_tallylog_line(line, line_num)
                if entry:
                    result["entries"].append(entry)
                    
                    # Update statistics
                    result["statistics"]["total_entries"] += 1
                    
                    username = entry.get("username")
                    if username:
                        failure_count = entry.get("failure_count", 1)
                        
                        if username in result["statistics"]["user_failure_counts"]:
                            result["statistics"]["user_failure_counts"][username] += failure_count
                        else:
                            result["statistics"]["user_failure_counts"][username] = failure_count
                            result["statistics"]["users_with_failures"] += 1
                        
                        result["statistics"]["total_failed_attempts"] += failure_count
                        
                        # Identify high-risk users (>5 failed attempts)
                        if result["statistics"]["user_failure_counts"][username] > 5:
                            if username not in result["statistics"]["high_risk_users"]:
                                result["statistics"]["high_risk_users"].append(username)
        
        # Calculate security summary
        _calculate_security_summary(result)
        
    except Exception as e:
        logger.error(f"Error parsing tallylog: {str(e)}")
        result["status"] = "error"
        result["error"] = str(e)
    
    return result


def _parse_binary_tallylog(log_path):
    """
    Parse binary tallylog format.
    
    Args:
        log_path (str): Path to the tallylog file
        
    Returns:
        dict: Parsed binary tallylog data or None if not binary format
    """
    result = {
        "entries": [],
        "statistics": {
            "total_entries": 0,
            "users_with_failures": 0,
            "total_failed_attempts": 0,
            "high_risk_users": [],
            "user_failure_counts": {},
            "security_summary": {
                "accounts_at_risk": 0,
                "potential_brute_force": 0,
                "locked_accounts": 0
            }
        }
    }
    
    try:
        with open(log_path, 'rb') as f:
            # Read the binary data
            data = f.read()
            
            # Tallylog binary format typically contains:
            # - User ID (4 bytes)
            # - Failure count (4 bytes)
            # This is a simplified parsing approach
            
            offset = 0
            entry_num = 0
            
            while offset + 8 <= len(data):
                try:
                    # Read UID and failure count
                    uid, failure_count = struct.unpack('II', data[offset:offset+8])
                    
                    if failure_count > 0:  # Only include entries with failures
                        entry = {
                            "entry_number": entry_num + 1,
                            "uid": uid,
                            "username": f"uid_{uid}",  # We don't have username mapping
                            "failure_count": failure_count,
                            "data_type": "binary",
                            "offset": offset
                        }
                        
                        result["entries"].append(entry)
                        
                        # Update statistics
                        result["statistics"]["total_entries"] += 1
                        result["statistics"]["users_with_failures"] += 1
                        result["statistics"]["total_failed_attempts"] += failure_count
                        result["statistics"]["user_failure_counts"][f"uid_{uid}"] = failure_count
                        
                        # Identify high-risk users
                        if failure_count > 5:
                            result["statistics"]["high_risk_users"].append(f"uid_{uid}")
                        
                        entry_num += 1
                    
                    offset += 8
                    
                except struct.error:
                    break
            
            if result["entries"]:
                return result
                
    except Exception:
        pass
    
    return None


def _parse_tallylog_line(line, line_num):
    """
    Parse a single tallylog text line.
    
    Args:
        line (str): Log line to parse
        line_num (int): Line number
        
    Returns:
        dict: Parsed entry or None
    """
    # Common tallylog text patterns
    patterns = [
        # Pattern: "User username: 5 failures"
        r'^User\s+(\w+):\s*(\d+)\s*failures?',
        # Pattern: "username: 3"
        r'^(\w+):\s*(\d+)$',
        # Pattern: "Failed login attempts for username: 7"
        r'Failed\s+login\s+attempts\s+for\s+(\w+):\s*(\d+)',
        # Pattern: "username has 4 failed login attempts"
        r'(\w+)\s+has\s+(\d+)\s+failed\s+login\s+attempts'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, line, re.IGNORECASE)
        if match:
            username, failure_count = match.groups()
            
            return {
                "username": username,
                "failure_count": int(failure_count),
                "data_type": "text",
                "risk_level": _assess_risk_level(int(failure_count))
            }
    
    # If no pattern matches, try to extract any useful information
    if any(keyword in line.lower() for keyword in ['fail', 'attempt', 'login', 'user']):
        return {
            "username": None,
            "failure_count": 0,
            "data_type": "text",
            "line_number": line_num,
            "raw_line": line,
            "risk_level": "unknown",
            "parse_note": "Could not parse specific failure count"
        }
    
    return None


def _assess_risk_level(failure_count):
    """
    Assess risk level based on failure count.
    
    Args:
        failure_count (int): Number of failed attempts
        
    Returns:
        str: Risk level (low, medium, high, critical)
    """
    if failure_count >= 20:
        return "critical"
    elif failure_count >= 10:
        return "high"
    elif failure_count >= 5:
        return "medium"
    else:
        return "low"


def _calculate_security_summary(result):
    """
    Calculate security summary statistics.
    
    Args:
        result (dict): Result dictionary to update
    """
    user_counts = result["statistics"]["user_failure_counts"]
    
    # Count accounts at risk (>3 failures)
    accounts_at_risk = sum(1 for count in user_counts.values() if count > 3)
    result["statistics"]["security_summary"]["accounts_at_risk"] = accounts_at_risk
    
    # Count potential brute force attempts (>10 failures)
    brute_force = sum(1 for count in user_counts.values() if count > 10)
    result["statistics"]["security_summary"]["potential_brute_force"] = brute_force
    
    # Count potentially locked accounts (>20 failures)
    locked_accounts = sum(1 for count in user_counts.values() if count > 20)
    result["statistics"]["security_summary"]["locked_accounts"] = locked_accounts