#!/usr/bin/env python3
"""
Group File Collector

This module handles collection and parsing of /etc/group file data.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_group_data(system_utils):
    """
    Collect and parse /etc/group file data.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Dictionary containing group file data
    """
    try:
        logger.info("Collecting group file data")
        
        # Get group file with structured parsing
        group_result = system_utils.run_command(["cat", "/etc/group"])
        group_data = {
            "success": group_result.get('success', False),
            "command": group_result.get('command'),
            "execution_time": group_result.get('execution_time'),
            "return_code": group_result.get('return_code')
        }
        
        if group_result.get('success'):
            group_data["data"] = _parse_group_file(group_result.get('stdout', ''))
        else:
            group_data["error"] = group_result.get('stderr', 'Unknown error')
            group_data["data"] = []
            logger.error(f"Failed to collect group file: {group_result}")
        
        return group_data
        
    except Exception as e:
        error_msg = f"Error in group data collection: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "data": [],
            "timestamp": time.time()
        }


def _parse_group_file(group_output):
    """
    Parse /etc/group file into structured format.
    
    Args:
        group_output (str): Raw group file content
        
    Returns:
        list: Structured group information
    """
    groups = []
    lines = group_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('#'):
            parts = line.split(':')
            if len(parts) >= 4:
                group_info = {
                    "groupName": parts[0],
                    "password": parts[1],
                    "gid": int(parts[2]) if parts[2].isdigit() else parts[2],
                    "members": parts[3].split(',') if parts[3] else [],
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                }
                
                # Determine group type
                if group_info["gid"] < 1000:
                    group_info["groupType"] = "system"
                else:
                    group_info["groupType"] = "user"
                
                groups.append(group_info)
    
    return groups