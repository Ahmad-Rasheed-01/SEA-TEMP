"""Process data collection module.

This module handles collection of running processes information using
the 'ps aux' command.
"""

import os
import time
import json
from pathlib import Path
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger


def collect_processes():
    """
    Collect running processes information using 'ps aux' command.
    
    Returns:
        dict: Process data with metadata and structured information from ps aux.
    """
    process_data = {}
    system_utils = SystemUtils()
    logger = get_logger()
    
    try:
        # Get process list using ps aux command
        ps_output = system_utils.run_command(["ps", "aux"])
        
        # Parse process information into structured format
        if ps_output.get('success') and ps_output.get('stdout'):
            processes = _parse_process_list(ps_output['stdout'])
            # Return only process data without metadata
            process_data["processes"] = processes
            logger.info(f"Process data collection completed successfully - collected {len(processes)} processes")
        else:
            logger.error("Failed to get ps aux output")
            process_data["processes"] = []
        
    except Exception as e:
        error_msg = f"Error collecting process data: {str(e)}"
        logger.error(error_msg)
        process_data["error"] = {
            "message": error_msg,
            "timestamp": time.time(),
            "type": "collection_error"
        }
    
    return process_data


def _parse_process_list(ps_output):
    """
    Parse ps aux command output into structured format.
    
    Args:
        ps_output (str): Raw ps aux command output
        
    Returns:
        list: Structured process information
    """
    logger = get_logger()
    processes = []
    lines = ps_output.strip().split('\n')
    
    logger.info(f"Total lines in ps output: {len(lines)}")
    
    # Skip header line
    for i, line in enumerate(lines[1:], 1):
        if line.strip():
            parts = line.split(None, 10)  # Split into max 11 parts
            
            if len(parts) >= 11:
                try:
                    process_info = {
                        "user": parts[0],
                        "pid": int(parts[1]),
                        "cpuPercent": float(parts[2]),
                        "memoryPercent": float(parts[3]),
                        "vsz": int(parts[4]),
                        "rss": int(parts[5]),
                        "tty": parts[6],
                        "stat": parts[7],
                        "start": parts[8],
                        "time": parts[9],
                        "command": parts[10],
                        "name": parts[10].split()[0] if parts[10] else ""
                    }
                    processes.append(process_info)
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse line {i}: {e}")
            else:
                logger.warning(f"Line {i} has insufficient parts: {len(parts)}")
    
    logger.info(f"Successfully parsed {len(processes)} processes")
    return processes