#!/usr/bin/env python3
"""
Passwd File Collector

This module handles collection and parsing of /etc/passwd file data.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_passwd_data(system_utils):
    """
    Collect and parse /etc/passwd file data.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Dictionary containing passwd file data
    """
    try:
        logger.info("Collecting passwd file data")
        
        # Get passwd file with structured parsing
        passwd_result = system_utils.run_command(["cat", "/etc/passwd"])
        passwd_data = {
            "success": passwd_result.get('success', False),
            "command": passwd_result.get('command'),
            "execution_time": passwd_result.get('execution_time'),
            "return_code": passwd_result.get('return_code')
        }
        
        if passwd_result.get('success'):
            passwd_data["data"] = _parse_passwd_file(passwd_result.get('stdout', ''))
        else:
            passwd_data["error"] = passwd_result.get('stderr', 'Unknown error')
            passwd_data["data"] = []
            logger.error(f"Failed to collect passwd file: {passwd_result}")
        
        return passwd_data
        
    except Exception as e:
        error_msg = f"Error in passwd data collection: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "data": [],
            "timestamp": time.time()
        }


def _parse_passwd_file(passwd_output):
    """
    Parse /etc/passwd file into structured format.
    
    Args:
        passwd_output (str): Raw passwd file content
        
    Returns:
        list: Structured user account information
    """
    users = []
    lines = passwd_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('#'):
            parts = line.split(':')
            if len(parts) >= 7:
                user_info = {
                    "username": parts[0],
                    "password": parts[1],  # Usually 'x' for shadow passwords
                    "uid": int(parts[2]) if parts[2].isdigit() else parts[2],
                    "gid": int(parts[3]) if parts[3].isdigit() else parts[3],
                    "gecos": parts[4],  # Full name/comment
                    "homeDirectory": parts[5],
                    "shell": parts[6],
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                }
                
                # Determine user type
                if user_info["uid"] == 0:
                    user_info["userType"] = "root"
                elif user_info["uid"] < 1000:
                    user_info["userType"] = "system"
                else:
                    user_info["userType"] = "regular"
                
                users.append(user_info)
    
    return users