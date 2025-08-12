"""File system data collection module.

This module handles collection of file system information including
mount points, disk usage, block devices, SUID/SGID files, and detailed
file metadata with timestamps and permissions.
"""

import os
import stat
import time
import json
from pathlib import Path
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger


def collect_file_system():
    """
    Collect comprehensive file system information including detailed metadata.
    
    Returns:
        dict: File system data with detailed metadata and timestamps.
    """
    fs_data = {}
    system_utils = SystemUtils()
    logger = get_logger()
    
    try:
        # Collection metadata
        fs_data["collectionInfo"] = {
            "type": "filesystem",
            "timestamp": time.time(),
            "extractor": "SEA_FileSystem"
        }
        
        # Get mount points with detailed information
        mount_output = system_utils.run_command(["mount"])
        fs_data["mounts"] = mount_output
        
        # Parse mount information into structured format
        if mount_output.get('success') and mount_output.get('output'):
            fs_data["mountPoints"] = _parse_mount_points(mount_output['output'])
        
        # Get disk usage
        df_output = system_utils.run_command(["df", "-h"])
        fs_data["disk_usage"] = df_output
        
        # Get detailed disk information
        fdisk_output = system_utils.run_command(["fdisk", "-l"])
        if fdisk_output.get('success'):
            fs_data["fdisk"] = fdisk_output
        
        # Get block devices with detailed info
        lsblk_output = system_utils.run_command(["lsblk", "-J"])  # JSON output for better parsing
        if lsblk_output.get('success'):
            fs_data["blockDevices"] = lsblk_output
        
        # Get filesystem types
        blkid_output = system_utils.run_command(["blkid"])
        if blkid_output.get('success'):
            fs_data["filesystemTypes"] = blkid_output
        
        # Get SUID/SGID files with detailed metadata
        suid_files = system_utils.run_command(["find", "/", "-type", "f", "(", "-perm", "-4000", "-o", "-perm", "-2000", ")", "-ls", "2>/dev/null"])
        if suid_files.get('success'):
            fs_data["suidSgidFiles"] = _parse_suid_files(suid_files.get('output', ''))
        
        # Collect detailed file metadata for critical system files
        fs_data["criticalFiles"] = _collect_critical_file_metadata(system_utils)
        
        # Get filesystem statistics
        fs_data["filesystemStats"] = _collect_filesystem_stats(system_utils)
        
        logger.info("File system data collection completed successfully")
        
    except Exception as e:
        error_msg = f"Error collecting file system data: {str(e)}"
        logger.error(error_msg)
        fs_data["error"] = {
            "message": error_msg,
            "timestamp": time.time(),
            "type": "collection_error"
        }
    
    return fs_data


def _parse_mount_points(mount_output):
    """
    Parse mount command output into structured format.
    
    Args:
        mount_output (str): Raw mount command output
        
    Returns:
        list: Structured mount point information
    """
    mount_points = []
    
    for line in mount_output.strip().split('\n'):
        if line.strip():
            parts = line.split()
            if len(parts) >= 6:
                mount_point = {
                    "device": parts[0],
                    "mountPoint": parts[2],
                    "filesystemType": parts[4],
                    "options": parts[5].strip('()'),
                    "timestamp": time.time()
                }
                mount_points.append(mount_point)
    
    return mount_points


def _parse_suid_files(suid_output):
    """
    Parse SUID/SGID files output into structured format.
    
    Args:
        suid_output (str): Raw find command output
        
    Returns:
        list: Structured SUID/SGID file information
    """
    suid_files = []
    
    for line in suid_output.strip().split('\n'):
        if line.strip():
            parts = line.split()
            if len(parts) >= 11:
                file_info = {
                    "path": ' '.join(parts[10:]),  # File path may contain spaces
                    "permissions": parts[2],
                    "owner": parts[4],
                    "group": parts[5],
                    "size": parts[6],
                    "modifiedDate": ' '.join(parts[7:10]),
                    "inode": parts[0],
                    "timestamp": time.time(),
                    "type": "suid" if parts[2].startswith('-r-s') or parts[2].startswith('-rwsr') else "sgid"
                }
                suid_files.append(file_info)
    
    return suid_files


def _collect_critical_file_metadata(system_utils):
    """
    Collect detailed metadata for critical system files.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        list: Critical file metadata
    """
    critical_files = [
        "/etc/passwd", "/etc/shadow", "/etc/group", "/etc/sudoers",
        "/etc/ssh/sshd_config", "/etc/hosts", "/etc/resolv.conf",
        "/etc/fstab", "/etc/crontab", "/boot/grub/grub.cfg",
        "/var/log/auth.log", "/var/log/secure", "/var/log/messages"
    ]
    
    file_metadata = []
    
    for file_path in critical_files:
        try:
            if os.path.exists(file_path):
                stat_info = os.stat(file_path)
                file_data = {
                    "path": file_path,
                    "fileName": os.path.basename(file_path),
                    "fileSize": stat_info.st_size,
                    "permissions": oct(stat_info.st_mode)[-3:],
                    "owner": stat_info.st_uid,
                    "group": stat_info.st_gid,
                    "dateModified": stat_info.st_mtime,
                    "dateAccessed": stat_info.st_atime,
                    "dateCreated": stat_info.st_ctime,
                    "inode": stat_info.st_ino,
                    "metaType": "File" if os.path.isfile(file_path) else "Dir",
                    "timestamp": time.time(),
                    "extractor": "SEA_FileSystem"
                }
                
                # Get extended attributes if available
                xattr_output = system_utils.run_command(["getfattr", "-d", file_path])
                if xattr_output.get('success'):
                    file_data["extendedAttributes"] = xattr_output.get('output', '')
                
                file_metadata.append(file_data)
                
        except (OSError, IOError) as e:
            # Log error but continue with other files
            continue
    
    return file_metadata


def _collect_filesystem_stats(system_utils):
    """
    Collect filesystem statistics and information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Filesystem statistics
    """
    stats = {}
    
    try:
        # Get filesystem usage statistics
        df_output = system_utils.run_command(["df", "-i"])  # Inode usage
        if df_output.get('success'):
            stats["inodeUsage"] = df_output
        
        # Get filesystem mount options
        findmnt_output = system_utils.run_command(["findmnt", "-D"])
        if findmnt_output.get('success'):
            stats["mountOptions"] = findmnt_output
        
        # Get filesystem types summary
        fs_types = system_utils.run_command(["findmnt", "-t", "ext4,ext3,ext2,xfs,btrfs,zfs", "-o", "TARGET,FSTYPE"])
        if fs_types.get('success'):
            stats["filesystemTypes"] = fs_types
        
        stats["timestamp"] = time.time()
        
    except Exception as e:
        stats["error"] = str(e)
    
    return stats