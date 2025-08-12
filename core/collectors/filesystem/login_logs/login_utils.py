"""Login log utilities for handling binary login log files.

This module provides utilities for discovering and reading binary login log files,
including rotated logs (.1, .2, etc.) and handling different binary formats.
"""

import os
import glob
import struct
from typing import List, Generator, Tuple
from infrastructure.logging import get_logger


def find_login_log_files(base_path: str) -> List[str]:
    """
    Find all login log files including rotated versions.
    
    Args:
        base_path (str): Base path of the login log file (e.g., /var/log/wtmp)
        
    Returns:
        List[str]: List of all login log file paths, sorted by modification time (newest first)
    """
    log_files = []
    
    # Add the main log file if it exists
    if os.path.exists(base_path):
        log_files.append(base_path)
    
    # Find rotated logs (e.g., wtmp.1, wtmp.2, etc.)
    rotated_pattern = f"{base_path}.*"
    for file_path in glob.glob(rotated_pattern):
        if file_path != base_path:  # Don't add the main file again
            log_files.append(file_path)
    
    # Sort by modification time (newest first)
    log_files.sort(key=lambda x: os.path.getmtime(x) if os.path.exists(x) else 0, reverse=True)
    
    return log_files


def read_binary_records(file_path: str, record_size: int, max_records: int = 1000) -> Generator[Tuple[str, bytes, int], None, None]:
    """
    Read binary records from a login log file.
    
    Args:
        file_path (str): Path to the binary log file
        record_size (int): Size of each binary record
        max_records (int): Maximum number of records to read
        
    Yields:
        Tuple[str, bytes, int]: (file_path, record_data, record_number)
    """
    logger = get_logger()
    
    try:
        logger.info(f"Reading binary log file: {file_path}")
        with open(file_path, 'rb') as f:
            record_num = 0
            while record_num < max_records:
                data = f.read(record_size)
                if len(data) < record_size:
                    break
                    
                record_num += 1
                yield file_path, data, record_num
                
    except Exception as e:
        logger.error(f"Error reading binary log file {file_path}: {str(e)}")
        return


def read_all_login_log_files(base_path: str, record_size: int, max_files: int = 10, max_records_per_file: int = 1000) -> Generator[Tuple[str, bytes, int], None, None]:
    """
    Read all login log files (current and rotated) for a given log type.
    
    Args:
        base_path (str): Base path of the login log file
        record_size (int): Size of each binary record
        max_files (int): Maximum number of log files to process
        max_records_per_file (int): Maximum records per file
        
    Yields:
        Tuple[str, bytes, int]: (file_path, record_data, record_number)
    """
    logger = get_logger()
    log_files = find_login_log_files(base_path)
    
    # Limit the number of files to process
    log_files = log_files[:max_files]
    
    for file_path in log_files:
        try:
            for file_path, record_data, record_num in read_binary_records(file_path, record_size, max_records_per_file):
                yield file_path, record_data, record_num
        except Exception as e:
            logger.error(f"Error processing login log file {file_path}: {str(e)}")
            continue


def get_login_log_file_info(base_path: str) -> dict:
    """
    Get information about all available login log files for a given base path.
    
    Args:
        base_path (str): Base path of the login log file
        
    Returns:
        dict: Information about available login log files
    """
    log_files = find_login_log_files(base_path)
    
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
                "binary": True
            })
        except Exception as e:
            file_info["files"].append({
                "path": file_path,
                "error": str(e)
            })
    
    return file_info


def parse_binary_timestamp(timestamp_data: bytes, format_str: str = 'l') -> int:
    """
    Parse binary timestamp from login log record.
    
    Args:
        timestamp_data (bytes): Binary timestamp data
        format_str (str): Struct format string for timestamp
        
    Returns:
        int: Unix timestamp or None if parsing fails
    """
    try:
        timestamp = struct.unpack(format_str, timestamp_data)[0]
        return int(timestamp) if timestamp > 0 else None
    except (struct.error, ValueError):
        return None


def clean_binary_string(data: bytes) -> str:
    """
    Clean binary string data by removing null bytes and decoding.
    
    Args:
        data (bytes): Binary string data
        
    Returns:
        str: Cleaned string
    """
    try:
        # Remove null bytes and decode
        cleaned = data.rstrip(b'\x00').decode('utf-8', errors='ignore')
        return cleaned.strip()
    except Exception:
        return ""