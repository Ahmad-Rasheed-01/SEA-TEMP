"""Log utilities for handling rotated and compressed log files.

This module provides utilities for discovering and reading log files,
including rotated logs (.1, .2, etc.) and compressed logs (.gz, .bz2, .xz).
"""

import os
import glob
import gzip
import bz2
import lzma
from typing import List, Generator, Tuple
from infrastructure.logging import get_logger


def find_log_files(base_path: str) -> List[str]:
    """
    Find all log files including rotated and compressed versions.
    
    Args:
        base_path (str): Base path of the log file (e.g., /var/log/syslog)
        
    Returns:
        List[str]: List of all log file paths, sorted by modification time (newest first)
    """
    log_files = []
    
    # Add the main log file if it exists
    if os.path.exists(base_path):
        log_files.append(base_path)
    
    # Find rotated logs (e.g., syslog.1, syslog.2, etc.)
    rotated_pattern = f"{base_path}.*"
    for file_path in glob.glob(rotated_pattern):
        if file_path != base_path:  # Don't add the main file again
            log_files.append(file_path)
    
    # Sort by modification time (newest first)
    log_files.sort(key=lambda x: os.path.getmtime(x) if os.path.exists(x) else 0, reverse=True)
    
    return log_files


def open_log_file(file_path: str):
    """
    Open a log file, handling compressed formats automatically.
    
    Args:
        file_path (str): Path to the log file
        
    Returns:
        file object: Opened file handle
    """
    if file_path.endswith('.gz'):
        return gzip.open(file_path, 'rt', encoding='utf-8', errors='ignore')
    elif file_path.endswith('.bz2'):
        return bz2.open(file_path, 'rt', encoding='utf-8', errors='ignore')
    elif file_path.endswith('.xz'):
        return lzma.open(file_path, 'rt', encoding='utf-8', errors='ignore')
    else:
        return open(file_path, 'r', encoding='utf-8', errors='ignore')


def read_all_log_files(base_path: str, max_files: int = 10) -> Generator[Tuple[str, str, int], None, None]:
    """
    Read all log files (current and rotated) for a given log type.
    
    Args:
        base_path (str): Base path of the log file
        max_files (int): Maximum number of log files to process
        
    Yields:
        Tuple[str, str, int]: (file_path, line_content, line_number)
    """
    logger = get_logger()
    log_files = find_log_files(base_path)
    
    # Limit the number of files to process
    log_files = log_files[:max_files]
    
    for file_path in log_files:
        try:
            logger.info(f"Reading log file: {file_path}")
            with open_log_file(file_path) as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:  # Skip empty lines
                        yield file_path, line, line_num
        except Exception as e:
            logger.error(f"Error reading log file {file_path}: {str(e)}")
            continue


def get_log_file_info(base_path: str) -> dict:
    """
    Get information about all available log files for a given base path.
    
    Args:
        base_path (str): Base path of the log file
        
    Returns:
        dict: Information about available log files
    """
    log_files = find_log_files(base_path)
    
    file_info = {
        "base_path": base_path,
        "total_files": len(log_files),
        "files": []
    }
    
    for file_path in log_files:
        try:
            stat = os.stat(file_path)
            file_info["files"].append({
                "path": file_path,
                "size": stat.st_size,
                "modified": stat.st_mtime,
                "compressed": file_path.endswith(('.gz', '.bz2', '.xz'))
            })
        except Exception as e:
            file_info["files"].append({
                "path": file_path,
                "error": str(e)
            })
    
    return file_info