#!/usr/bin/env python3
"""
Home Directories Collector

This module handles collection and parsing of user home directory information.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_home_directories_data(system_utils):
    """
    Collect information about user home directories by extracting home directory paths from /etc/passwd.
    Consolidates directory information and usage data into a single comprehensive structure.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Home directory information with structured parsed data including usage information
    """
    home_data = {}
    
    try:
        logger.info("Collecting home directories data from /etc/passwd")
        
        # Get user information from /etc/passwd to extract home directories
        passwd_result = system_utils.run_command(["cat", "/etc/passwd"])
        home_data["homeDirectories"] = {
            "success": passwd_result.get('success', False),
            "command": ["cat", "/etc/passwd", "and", "du", "-sh", "<home_directories>"],
            "execution_time": passwd_result.get('execution_time'),
            "return_code": passwd_result.get('return_code')
        }
        
        if passwd_result.get('success'):
            # Parse home directories with integrated usage information
            home_data["homeDirectories"]["data"] = _parse_home_directories_with_usage(system_utils, passwd_result.get('stdout', ''))
        else:
            home_data["homeDirectories"]["error"] = passwd_result.get('stderr', 'Unknown error')
            home_data["homeDirectories"]["data"] = []
            logger.warning(f"Failed to read /etc/passwd for home directories: {passwd_result}")
        
        # Check for common user files
        user_files_data = _collect_user_config_files(system_utils)
        if user_files_data:
            home_data["userConfigFiles"] = user_files_data
        
        return home_data
        
    except Exception as e:
        error_msg = f"Error in home directories collection: {str(e)}"
        logger.error(error_msg)
        return {
            "homeDirectoriesError": {
                "error": error_msg,
                "timestamp": time.time()
            }
        }


def _is_safe_home_directory(home_dir):
    """
    Check if a directory is safe to analyze for disk usage.
    Excludes system directories that could cause performance issues.
    
    Args:
        home_dir (str): Home directory path
        
    Returns:
        bool: True if safe to analyze, False otherwise
    """
    if not home_dir or home_dir in ['/dev/null', '/nonexistent', '']:
        return False
    
    # System directories that should never be analyzed
    system_dirs = ['/', '/bin', '/sbin', '/usr', '/var', '/opt', '/boot', '/sys', '/proc', '/dev', '/etc', '/lib', '/lib64']
    
    # Check if it's a system directory
    if home_dir in system_dirs:
        return False
    
    # Check if it starts with system paths (but allow /var/www, /var/mail, etc. for service accounts)
    if home_dir.startswith(('/bin/', '/sbin/', '/usr/bin/', '/usr/sbin/', '/boot/', '/sys/', '/proc/', '/dev/', '/lib/')):
        return False
    
    # Allow common service account directories that are forensically relevant
    service_dirs = ['/var/www', '/var/mail', '/var/spool', '/var/lib', '/var/cache', '/var/log']
    for service_dir in service_dirs:
        if home_dir.startswith(service_dir):
            return True
    
    # Allow typical user home directories
    if home_dir.startswith(('/home/', '/root')) or home_dir == '/root':
        return True
    
    # For other directories, be conservative but allow them
    return True


def _parse_home_directories_with_usage(system_utils, passwd_output):
    """
    Parse /etc/passwd to extract user home directories and get their information including disk usage.
    Consolidates directory metadata and usage information into a single comprehensive structure.
    
    Args:
        system_utils: SystemUtils instance
        passwd_output (str): Raw passwd file content
        
    Returns:
        list: Structured home directory information with integrated usage data
    """
    directories = []
    lines = passwd_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('#'):
            parts = line.split(':')
            if len(parts) >= 7:
                username = parts[0]
                uid = int(parts[2]) if parts[2].isdigit() else parts[2]
                gid = int(parts[3]) if parts[3].isdigit() else parts[3]
                home_dir = parts[5]
                shell = parts[6]
                
                # Include all users with valid home directories (forensic completeness)
                # Use safety check to exclude system directories that would cause performance issues
                if _is_safe_home_directory(home_dir):
                    logger.debug(f"Processing home directory: {home_dir} for user: {username}")
                    
                    # Get directory information using ls -ld
                    dir_info_result = system_utils.run_command(["ls", "-ld", home_dir])
                    
                    # Get directory usage using du -sh with timeout to prevent hanging
                    # Use a reasonable timeout for disk usage analysis
                    du_result = system_utils.run_command(["du", "-sh", home_dir], timeout=30)
                    
                    if dir_info_result.get('success') and dir_info_result.get('stdout'):
                        ls_output = dir_info_result.get('stdout').strip()
                        if ls_output:
                            parts_ls = ls_output.split()
                            if len(parts_ls) >= 9:
                                # Parse disk usage information
                                usage_size = "0"
                                usage_size_bytes = 0
                                usage_accessible = False
                                usage_error = None
                                
                                if du_result.get('success') and du_result.get('stdout'):
                                    du_output = du_result.get('stdout').strip()
                                    if du_output:
                                        parts_du = du_output.split('\t') if '\t' in du_output else du_output.split()
                                        if len(parts_du) >= 1:
                                            usage_size = parts_du[0]
                                            usage_size_bytes = _convert_size_to_bytes(parts_du[0])
                                            usage_accessible = True
                                else:
                                    # Handle timeout and other errors gracefully
                                    error_msg = du_result.get('stderr', 'Directory usage not accessible')
                                    if 'timeout' in error_msg.lower() or du_result.get('return_code') == 124:
                                        usage_error = f"Disk usage analysis timed out for {home_dir}"
                                        logger.warning(f"du command timed out for directory: {home_dir}")
                                    else:
                                        usage_error = error_msg
                                
                                dir_info = {
                                    "username": username,
                                    "uid": uid,
                                    "gid": gid,
                                    "permissions": parts_ls[0],
                                    "links": parts_ls[1],
                                    "owner": parts_ls[2],
                                    "group": parts_ls[3],
                                    "size": parts_ls[4],
                                    "month": parts_ls[5],
                                    "day": parts_ls[6],
                                    "time": parts_ls[7],
                                    "directoryName": home_dir.split('/')[-1] if '/' in home_dir else home_dir,
                                    "fullPath": home_dir,
                                    "isUserDirectory": True,
                                    "shell": shell,
                                    "exists": True,
                                    "diskUsage": {
                                        "size": usage_size,
                                        "sizeBytes": usage_size_bytes,
                                        "accessible": usage_accessible,
                                        "error": usage_error
                                    },
                                    "timestamp": time.time(),
                                    "extractor": "SEA_Users"
                                }
                                directories.append(dir_info)
                    else:
                        # Directory doesn't exist or can't be accessed
                        dir_info = {
                            "username": username,
                            "uid": uid,
                            "gid": gid,
                            "permissions": "unknown",
                            "links": "unknown",
                            "owner": "unknown",
                            "group": "unknown",
                            "size": "unknown",
                            "month": "unknown",
                            "day": "unknown",
                            "time": "unknown",
                            "directoryName": home_dir.split('/')[-1] if '/' in home_dir else home_dir,
                            "fullPath": home_dir,
                            "isUserDirectory": True,
                            "shell": shell,
                            "exists": False,
                            "diskUsage": {
                                "size": "0",
                                "sizeBytes": 0,
                                "accessible": False,
                                "error": "Directory not accessible"
                            },
                            "error": dir_info_result.get('stderr', 'Directory not accessible'),
                            "timestamp": time.time(),
                            "extractor": "SEA_Users"
                        }
                        directories.append(dir_info)
                else:
                    logger.debug(f"Skipping system directory: {home_dir} for user: {username} (performance optimization)")
                    continue
    
    return directories


# The _collect_directory_usage_from_passwd function has been removed as its functionality
# has been integrated into _parse_home_directories_with_usage for better data consolidation


def _parse_directory_usage(du_output):
    """
    Parse du -sh output into structured format (legacy function, kept for compatibility).
    
    Args:
        du_output (str): Raw du command output
        
    Returns:
        list: Structured directory usage information
    """
    usage_info = []
    lines = du_output.strip().split('\n')
    
    for line in lines:
        if line.strip():
            parts = line.split('\t') if '\t' in line else line.split()
            if len(parts) >= 2:
                usage_data = {
                    "size": parts[0],
                    "path": parts[1],
                    "directoryName": parts[1].split('/')[-1] if '/' in parts[1] else parts[1],
                    "sizeBytes": _convert_size_to_bytes(parts[0]),
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                }
                usage_info.append(usage_data)
    
    return usage_info


def _convert_size_to_bytes(size_str):
    """
    Convert human-readable size to bytes.
    
    Args:
        size_str (str): Size string like '1.2G', '500M', '4K'
        
    Returns:
        int: Size in bytes (approximate)
    """
    try:
        size_str = size_str.strip().upper()
        if size_str.endswith('K'):
            return int(float(size_str[:-1]) * 1024)
        elif size_str.endswith('M'):
            return int(float(size_str[:-1]) * 1024 * 1024)
        elif size_str.endswith('G'):
            return int(float(size_str[:-1]) * 1024 * 1024 * 1024)
        elif size_str.endswith('T'):
            return int(float(size_str[:-1]) * 1024 * 1024 * 1024 * 1024)
        else:
            return int(float(size_str))
    except (ValueError, IndexError):
        return 0


def _collect_user_config_files(system_utils):
    """
    Collect common user configuration files.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        list: List of found user configuration files
    """
    user_files_list = []
    common_files = [".bashrc", ".bash_history", ".ssh/authorized_keys", ".profile"]
    
    for home_dir in ["/root", "/home/*"]:
        for file_name in common_files:
            file_check = system_utils.run_command(["find", home_dir, "-name", file_name, "-type", "f", "2>/dev/null"])
            if file_check.get('success') and file_check.get('stdout'):
                # Parse found files
                found_files = file_check.get('stdout', '').strip().split('\n')
                for file_path in found_files:
                    if file_path.strip():
                        user_file_info = {
                            "fileName": file_name,
                            "filePath": file_path.strip(),
                            "homeDirectory": "/".join(file_path.strip().split("/")[:-1]) if "/" in file_path else "",
                            "fileType": "config" if file_name in [".bashrc", ".profile"] else "history" if "history" in file_name else "security",
                            "timestamp": time.time(),
                            "extractor": "SEA_Users"
                        }
                        user_files_list.append(user_file_info)
    
    return user_files_list