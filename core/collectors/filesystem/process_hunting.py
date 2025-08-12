"""Process hunting data collection module.

This module handles collection of executable files metadata and hashes for running processes.
"""

import os
import time
import hashlib
from pathlib import Path
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger


def get_file_hash(file_path, algorithm='sha256'):
    """
    Calculate hash of a file.
    
    Args:
        file_path (str): Path to the file
        algorithm (str): Hash algorithm to use (default: sha256)
        
    Returns:
        str: Hash value or None if error
    """
    try:
        hash_obj = hashlib.new(algorithm)
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except Exception:
        return None


def get_file_metadata(file_path):
    """
    Get metadata for a file.
    
    Args:
        file_path (str): Path to the file
        
    Returns:
        dict: File metadata or None if error
    """
    try:
        stat_info = os.stat(file_path)
        return {
            "path": file_path,
            "size": stat_info.st_size,
            "mode": oct(stat_info.st_mode),
            "uid": stat_info.st_uid,
            "gid": stat_info.st_gid,
            "atime": stat_info.st_atime,
            "mtime": stat_info.st_mtime,
            "ctime": stat_info.st_ctime,
            "inode": stat_info.st_ino,
            "device": stat_info.st_dev,
            "nlink": stat_info.st_nlink
        }
    except Exception:
        return None


def parse_ps_aux_line(line):
    """
    Parse a single line from ps aux output to extract command path.
    
    Args:
        line (str): A line from ps aux output
        
    Returns:
        str: Executable path or None
    """
    parts = line.split(None, 10)
    
    if len(parts) < 11:
        return None
        
    command = parts[10] if len(parts) > 10 else ""
    
    # Extract the executable path from the command
    # Handle cases like "/usr/bin/python script.py" or "[kernel_thread]"
    if command.startswith('[') and command.endswith(']'):
        return None  # Skip kernel threads
    
    # Get the first part of the command (the executable)
    executable = command.split()[0] if command.split() else ""
    
    # Return absolute path if it exists
    if executable and os.path.isfile(executable):
        return os.path.abspath(executable)
    
    return None


def collect_process_hunting():
    """
    Collect metadata and hashes of executable files for running processes.
    
    Returns:
        dict: Process hunting data with metadata and hashes.
    """
    executable_data = {}
    system_utils = SystemUtils()
    logger = get_logger()
    
    try:
        # Get process list using ps aux
        ps_output = system_utils.run_command(["ps", "aux"])
        if ps_output.get('success'):
            raw_output = ps_output.get('stdout', '')
            lines = raw_output.strip().split('\n')
            
            # Track unique executables to avoid duplicates
            unique_executables = set()
            executables_info = []
            
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                    
                # Skip header line
                if i == 0 or ('USER' in line and 'PID' in line):
                    continue
                
                # Parse executable path from process line
                executable_path = parse_ps_aux_line(line)
                if executable_path and executable_path not in unique_executables:
                    unique_executables.add(executable_path)
                    
                    # Get file metadata
                    metadata = get_file_metadata(executable_path)
                    if metadata:
                        # Calculate hashes
                        sha256_hash = get_file_hash(executable_path, 'sha256')
                        md5_hash = get_file_hash(executable_path, 'md5')
                        
                        executable_info = {
                            "metadata": metadata,
                            "hashes": {
                                "sha256": sha256_hash,
                                "md5": md5_hash
                            }
                        }
                        
                        executables_info.append(executable_info)
            
            # Return the executable data directly as the main result
            executable_data = executables_info
            
        else:
            executable_data = []
        
        logger.info(f"Process hunting collection completed successfully. Found {len(executable_data) if isinstance(executable_data, list) else 0} unique executables")
        
    except Exception as e:
        error_msg = f"Error collecting process hunting data: {str(e)}"
        logger.error(error_msg)
        executable_data["error"] = {
            "message": error_msg,
            "timestamp": time.time(),
            "type": "collection_error"
        }
    
    return executable_data