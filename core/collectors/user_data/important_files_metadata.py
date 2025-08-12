"""User-Access-Oriented Data Collection Module.

This module implements comprehensive collection of user-oriented paths and files
based on the approach defined in user_access_paths.md. It collects detailed
metadata for files that have been accessed, modified, or created within 60 days,
organized into logical categories for triage purposes.
"""

import os
import stat
import time
from pathlib import Path
from infrastructure.general.system_utils import SystemUtils
from infrastructure.utils.general import run_command
from infrastructure.logging import get_logger
from infrastructure.security.hash_utils import HashUtils


def collect_data_accessed():
    """
    Collect user-access-oriented data with comprehensive metadata.
    
    Collects files from predefined user-oriented paths where at least one
    timestamp (access, modify, change, birth) is within 60 days from execution.
    Output is organized into subsections based on categories.
    
    Returns:
        dict: User-access-oriented data organized by categories.
    """
    logger = get_logger()
    accessed_data = {
        "collection_info": {
            "collection_time": int(time.time()),
            "criteria": "Files with timestamps within 60 days",
            "timestamp_format": "Unix timestamp (seconds since epoch)"
        }
    }
    
    # Define the 7 categories from user_access_paths.md
    categories = {
        "user_home_directories": {
            "description": "Primary user data storage",
            "paths": ["/home/*", "/root"]
        },
        "removable_media": {
            "description": "External storage and removable devices",
            "paths": ["/media/*", "/mnt/*", "/run/media/*"]
        },
        "user_installed_software": {
            "description": "User-installed applications and tools",
            "paths": ["/opt/*", "/usr/local/*"]
        },
        "temporary_shared_locations": {
            "description": "Temporary files and shared storage",
            "paths": ["/tmp/*", "/var/tmp/*", "/srv/*", "/var/www/*", "/var/ftp/*", "/var/mail/*", "/var/spool/*"]
        },
        "development_programming": {
            "description": "Development environments and tools",
            "paths": ["/var/lib/docker/volumes/*", "/usr/share/wordlists/*"]
        },
        "system_config_user_modified": {
            "description": "System configuration files commonly modified by users",
            "paths": ["/etc/*"]
        },
        "log_files_user_relevant": {
            "description": "Log files containing user activity traces",
            "paths": ["/var/log/*"]
        }
    }
    
    # 60 days in seconds
    sixty_days_ago = time.time() - (60 * 24 * 60 * 60)
    
    try:
        for category_name, category_info in categories.items():
            logger.info(f"Collecting data for category: {category_name}")
            accessed_data[category_name] = {
                "description": category_info["description"],
                "files": [],
                "collection_stats": {
                    "total_files": 0,
                    "total_directories": 0,
                    "errors": []
                }
            }
            
            for path_pattern in category_info["paths"]:
                try:
                    files_data = _collect_files_from_path(path_pattern, sixty_days_ago, logger)
                    accessed_data[category_name]["files"].extend(files_data["files"])
                    accessed_data[category_name]["collection_stats"]["total_files"] += files_data["stats"]["files"]
                    accessed_data[category_name]["collection_stats"]["total_directories"] += files_data["stats"]["directories"]
                    accessed_data[category_name]["collection_stats"]["errors"].extend(files_data["errors"])
                except Exception as e:
                    error_msg = f"Error collecting from {path_pattern}: {str(e)}"
                    logger.error(error_msg)
                    accessed_data[category_name]["collection_stats"]["errors"].append(error_msg)
    
    except Exception as e:
        logger.error(f"Critical error in data collection: {str(e)}")
        accessed_data["critical_error"] = str(e)
    
    return accessed_data


def _collect_files_from_path(path_pattern, cutoff_time, logger):
    """
    Collect files from a specific path pattern with detailed metadata.
    
    Args:
        path_pattern (str): Path pattern to search (may contain wildcards)
        cutoff_time (float): Unix timestamp cutoff for file selection
        logger: Logger instance
    
    Returns:
        dict: Collection results with files and statistics
    """
    result = {
        "files": [],
        "stats": {"files": 0, "directories": 0},
        "errors": []
    }
    
    try:
        # Handle wildcard patterns
        if '*' in path_pattern:
            base_path = path_pattern.split('*')[0].rstrip('/')
            if os.path.exists(base_path):
                visited_inodes = set()  # Share the same set for all items in this path pattern
                for item in os.listdir(base_path):
                    full_path = os.path.join(base_path, item)
                    _process_path_recursively(full_path, cutoff_time, result, logger, visited_inodes)
        else:
            # Direct path
            if os.path.exists(path_pattern):
                _process_path_recursively(path_pattern, cutoff_time, result, logger)
    
    except Exception as e:
        error_msg = f"Error processing path pattern {path_pattern}: {str(e)}"
        result["errors"].append(error_msg)
        logger.error(error_msg)
    
    return result


def _process_path_recursively(path, cutoff_time, result, logger, visited_inodes=None, max_depth=3, current_depth=0):
    """
    Recursively process a path and collect file metadata.
    
    Args:
        path (str): Path to process
        cutoff_time (float): Unix timestamp cutoff
        result (dict): Result dictionary to populate
        logger: Logger instance
        visited_inodes (set): Set of visited inodes to prevent infinite loops
        max_depth (int): Maximum recursion depth
        current_depth (int): Current recursion depth
    """
    if visited_inodes is None:
        visited_inodes = set()
    
    # Prevent infinite recursion
    if current_depth > max_depth:
        result["errors"].append(f"Maximum recursion depth reached for {path}")
        return
    
    try:
        if not os.path.exists(path):
            return
        
        # Get file stats
        try:
            file_stat = os.lstat(path)  # Use lstat to handle symlinks properly
        except (OSError, PermissionError) as e:
            result["errors"].append(f"Cannot access {path}: {str(e)}")
            return
        
        # Check for circular references using inode
        inode_key = (file_stat.st_dev, file_stat.st_ino)
        if inode_key in visited_inodes:
            return  # Skip already processed files/directories
        visited_inodes.add(inode_key)
        
        # Check if any timestamp is within the cutoff period
        timestamps = {
            "access_time": file_stat.st_atime,
            "modify_time": file_stat.st_mtime,
            "change_time": file_stat.st_ctime
        }
        
        # Add birth time if available (Linux ext4, btrfs, etc.)
        if hasattr(file_stat, 'st_birthtime'):
            timestamps["birth_time"] = file_stat.st_birthtime
            
        # Add creation time if available (mandatory collection)
        # On some filesystems, creation time and birth time can be separate
        if hasattr(file_stat, 'st_crtime'):
            timestamps["creation_time"] = file_stat.st_crtime
        
        # Check if any timestamp is recent enough
        if not any(ts >= cutoff_time for ts in timestamps.values()):
            return
        
        # Collect detailed metadata
        file_metadata = {
            "absolute_path": os.path.abspath(path),
            "timestamps": {k: int(v) for k, v in timestamps.items()},
            "inode_number": file_stat.st_ino,
            "file_size": file_stat.st_size,
            "block_size": file_stat.st_blksize if hasattr(file_stat, 'st_blksize') else None,
            "blocks": file_stat.st_blocks if hasattr(file_stat, 'st_blocks') else None,
            "file_type": _get_file_type(file_stat.st_mode),
            "device_info": {
                "device_id": file_stat.st_dev,
                "rdev": file_stat.st_rdev if stat.S_ISCHR(file_stat.st_mode) or stat.S_ISBLK(file_stat.st_mode) else None
            },
            "hard_link_count": file_stat.st_nlink,
            "permissions": {
                "mode": oct(file_stat.st_mode)[-3:],
                "readable": os.access(path, os.R_OK),
                "writable": os.access(path, os.W_OK),
                "executable": os.access(path, os.X_OK)
            },
            "ownership": {
                "uid": file_stat.st_uid,
                "gid": file_stat.st_gid
            }
        }
        
        # Try to get extended attributes
        try:
            if hasattr(os, 'listxattr'):
                xattrs = os.listxattr(path)
                if xattrs:
                    file_metadata["extended_attributes"] = {}
                    for attr in xattrs:
                        try:
                            file_metadata["extended_attributes"][attr] = os.getxattr(path, attr).decode('utf-8', errors='ignore')
                        except (OSError, UnicodeDecodeError):
                            file_metadata["extended_attributes"][attr] = "<binary_data>"
        except Exception:
            pass  # Extended attributes not available or accessible
        
        # Calculate file hashes for regular files (skip large files to improve performance)
        if os.path.isfile(path) and os.access(path, os.R_OK):
            # Skip files larger than 10MB to prevent performance issues
            if file_metadata["file_size"] > 10 * 1024 * 1024:
                file_metadata["hashes"] = {
                    "md5": None,
                    "sha256": None,
                    "error": "File too large for hash calculation (>10MB)"
                }
            else:
                hash_utils = HashUtils()
                try:
                    # Only calculate SHA256 to reduce processing time
                    sha256_hash = hash_utils.calculate_file_hash(path, 'sha256')
                    file_metadata["hashes"] = {
                        "md5": None,  # Skip MD5 to save time
                        "sha256": sha256_hash
                    }
                except Exception as e:
                    file_metadata["hashes"] = {
                        "md5": None,
                        "sha256": None,
                        "error": str(e)
                    }
        
        result["files"].append(file_metadata)
        
        if os.path.isdir(path) and not os.path.islink(path):  # Don't follow symbolic links to directories
            result["stats"]["directories"] += 1
            
            # Skip certain directories that are typically large but less forensically interesting
            skip_dirs = {'.git', '.svn', '.hg', '__pycache__', '.cache', 'node_modules', '.npm', 
                        '.gradle', '.m2', '.cargo', 'target', 'build', 'dist', '.vscode', 
                        '.idea', '.DS_Store', 'Thumbs.db'}
            
            dir_name = os.path.basename(path)
            if dir_name in skip_dirs:
                result["errors"].append(f"Skipped directory {path}: excluded directory type")
                return
            
            # Recursively process directory contents with file count limit
            try:
                items = os.listdir(path)
                # Limit the number of items processed per directory to prevent excessive crawling
                if len(items) > 500:
                    result["errors"].append(f"Directory {path} has {len(items)} items, limiting to first 500")
                    items = items[:500]
                
                for item in items:
                    item_path = os.path.join(path, item)
                    _process_path_recursively(item_path, cutoff_time, result, logger, visited_inodes, max_depth, current_depth + 1)
            except (OSError, PermissionError) as e:
                result["errors"].append(f"Cannot list directory {path}: {str(e)}")
        else:
            result["stats"]["files"] += 1
    
    except Exception as e:
        error_msg = f"Error processing {path}: {str(e)}"
        result["errors"].append(error_msg)
        logger.error(error_msg)


def _get_file_type(mode):
    """
    Determine file type from stat mode.
    
    Args:
        mode (int): File mode from stat
    
    Returns:
        str: Human-readable file type
    """
    if stat.S_ISREG(mode):
        return "regular_file"
    elif stat.S_ISDIR(mode):
        return "directory"
    elif stat.S_ISLNK(mode):
        return "symbolic_link"
    elif stat.S_ISCHR(mode):
        return "character_device"
    elif stat.S_ISBLK(mode):
        return "block_device"
    elif stat.S_ISFIFO(mode):
        return "named_pipe"
    elif stat.S_ISSOCK(mode):
        return "socket"
    else:
        return "unknown"