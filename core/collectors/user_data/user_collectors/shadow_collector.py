#!/usr/bin/env python3
"""
Shadow File Collector

This module handles collection and parsing of /etc/shadow file data.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_shadow_data(system_utils):
    """
    Collect and parse /etc/shadow file data.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Dictionary containing shadow file data
    """
    try:
        logger.info("Collecting shadow file data")
        
        # Get shadow file with structured parsing
        shadow_result = system_utils.run_command(["cat", "/etc/shadow"])
        shadow_data = {
            "success": shadow_result.get('success', False),
            "command": shadow_result.get('command'),
            "execution_time": shadow_result.get('execution_time'),
            "return_code": shadow_result.get('return_code')
        }
        
        if shadow_result.get('success'):
            shadow_data["data"] = _parse_shadow_file(shadow_result.get('stdout', ''))
        else:
            shadow_data["error"] = shadow_result.get('stderr', 'Unknown error')
            shadow_data["data"] = []
            logger.warning(f"Shadow file access failed (may require root): {shadow_result}")
        
        return shadow_data
        
    except Exception as e:
        error_msg = f"Error in shadow data collection: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "data": [],
            "timestamp": time.time()
        }


def _parse_shadow_file(shadow_output):
    """
    Parse /etc/shadow file into structured format.
    
    Args:
        shadow_output (str): Raw shadow file content
        
    Returns:
        list: Structured password information
    """
    password_info = []
    lines = shadow_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('#'):
            parts = line.split(':')
            if len(parts) >= 9:
                pwd_info = {
                    "username": parts[0],
                    "passwordHash": parts[1] if parts[1] != '!' and parts[1] != '*' else "N/A",
                    "lastChanged": parts[2],
                    "minAge": parts[3],
                    "maxAge": parts[4],
                    "warnPeriod": parts[5],
                    "inactivityPeriod": parts[6],
                    "expirationDate": parts[7],
                    "reserved": parts[8],
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                }
                
                # Determine password status
                if parts[1] in ['!', '*', '']:
                    pwd_info["passwordStatus"] = "locked"
                elif parts[1].startswith('!'):
                    pwd_info["passwordStatus"] = "disabled"
                else:
                    pwd_info["passwordStatus"] = "active"
                
                password_info.append(pwd_info)
    
    return password_info