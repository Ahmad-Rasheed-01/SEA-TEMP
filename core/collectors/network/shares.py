"""Network shares data collection module.

This module handles collection of network share information including
NFS exports, mounts, Samba configuration, and CIFS shares.
"""

import time
from infrastructure.general.system_utils import SystemUtils


def collect_network_shares():
    """
    Collect information about network shares.
    
    Returns:
        dict: Network shares data.
    """
    shares_data = {}
    system_utils = SystemUtils()
    
    try:
        # Get NFS exports configuration
        nfs_exports = system_utils.run_command(["cat", "/etc/exports"])
        if nfs_exports.get('success'):
            shares_data["nfsExports"] = {
                "exports": _parse_nfs_exports(nfs_exports.get('stdout', '')),
                "commands_used": ["cat /etc/exports"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            error_msg = nfs_exports.get('stderr', '')
            if 'No such file or directory' in error_msg:
                error_description = "File not found: /etc/exports does not exist"
            elif 'Permission denied' in error_msg:
                error_description = "Permission denied: Cannot access /etc/exports"
            else:
                error_description = f"Command failed: {error_msg}" if error_msg else "Command failed"
            
            shares_data["nfsExports"] = {
                "exports": [],
                "commands_used": ["cat /etc/exports"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": error_description
            }
        
        # Get NFS mounts
        nfs_mounts = system_utils.run_command(["grep", "nfs", "/proc/mounts"])
        if nfs_mounts.get('success'):
            shares_data["nfsMounts"] = {
                "mounts": _parse_mount_output(nfs_mounts.get('stdout', ''), "nfs"),
                "commands_used": ["grep nfs /proc/mounts"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            error_msg = nfs_mounts.get('stderr', '')
            if 'No such file or directory' in error_msg:
                error_description = "File not found: /proc/mounts does not exist"
            elif nfs_mounts.get('return_code') == 1:
                error_description = "No NFS mounts found in /proc/mounts"
            else:
                error_description = f"Command failed: {error_msg}" if error_msg else "Command failed"
            
            shares_data["nfsMounts"] = {
                "mounts": [],
                "commands_used": ["grep nfs /proc/mounts"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": error_description
            }
        

        
        # Get Samba shares status
        samba_shares = system_utils.run_command(["smbstatus", "-S"])
        if samba_shares.get('success'):
            shares_data["sambaShares"] = {
                "shares": _parse_samba_shares(samba_shares.get('stdout', '')),
                "commands_used": ["smbstatus -S"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            error_msg = samba_shares.get('stderr', '')
            if 'command not found' in error_msg.lower() or 'No such file or directory' in error_msg:
                error_description = "Command not found: smbstatus is not installed or not in PATH"
            elif 'Permission denied' in error_msg:
                error_description = "Permission denied: Cannot execute smbstatus command"
            elif 'smbd not running' in error_msg.lower():
                error_description = "Samba daemon not running"
            else:
                error_description = f"Command failed: {error_msg}" if error_msg else "Command failed"
            
            shares_data["sambaShares"] = {
                "shares": [],
                "commands_used": ["smbstatus -S"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": error_description
            }
        
        # Get mounted CIFS shares
        cifs_mounts = system_utils.run_command(["grep", "cifs", "/proc/mounts"])
        if cifs_mounts.get('success'):
            shares_data["cifsMounts"] = {
                "mounts": _parse_mount_output(cifs_mounts.get('stdout', ''), "cifs"),
                "commands_used": ["grep cifs /proc/mounts"],
                "timestamp": time.time(),
                "extractor": "SEA_Network"
            }
        else:
            error_msg = cifs_mounts.get('stderr', '')
            if 'No such file or directory' in error_msg:
                error_description = "File not found: /proc/mounts does not exist"
            elif cifs_mounts.get('return_code') == 1:
                error_description = "No CIFS mounts found in /proc/mounts"
            else:
                error_description = f"Command failed: {error_msg}" if error_msg else "Command failed"
            
            shares_data["cifsMounts"] = {
                "mounts": [],
                "commands_used": ["grep cifs /proc/mounts"],
                "timestamp": time.time(),
                "extractor": "SEA_Network",
                "error": error_description
            }
        
    except Exception as e:
        shares_data["error"] = str(e)
    
    return shares_data


def _parse_nfs_exports(exports_output):
    """
    Parse NFS exports configuration into structured format.
    
    Args:
        exports_output (str): Raw /etc/exports content
        
    Returns:
        list: Structured NFS exports information
    """
    exports = []
    lines = exports_output.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#'):
            parts = line.split()
            if len(parts) >= 2:
                export_info = {
                    "path": parts[0],
                    "clients": [],
                    "options": [],
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                
                # Parse client and options
                for part in parts[1:]:
                    if '(' in part and ')' in part:
                        client_opts = part.split('(')
                        client = client_opts[0]
                        options = client_opts[1].rstrip(')').split(',')
                        export_info["clients"].append({
                            "client": client,
                            "options": options
                        })
                    else:
                        export_info["clients"].append({
                            "client": part,
                            "options": []
                        })
                
                exports.append(export_info)
    
    return exports


def _parse_mount_output(mount_output, mount_type):
    """
    Parse mount output for specific filesystem type.
    
    Args:
        mount_output (str): Raw mount command output
        mount_type (str): Type of mount (nfs, cifs, etc.)
        
    Returns:
        list: Structured mount information
    """
    mounts = []
    lines = mount_output.strip().split('\n')
    
    for line in lines:
        if line.strip():
            parts = line.split()
            if len(parts) >= 6:
                mount_info = {
                    "device": parts[0],
                    "mountpoint": parts[1],
                    "filesystem": parts[2],
                    "options": parts[3].split(',') if len(parts) > 3 else [],
                    "dump": parts[4] if len(parts) > 4 else "0",
                    "pass": parts[5] if len(parts) > 5 else "0",
                    "type": mount_type,
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                mounts.append(mount_info)
    
    return mounts





def _parse_samba_shares(shares_output):
    """
    Parse smbstatus -S output into structured format.
    
    Args:
        shares_output (str): Raw smbstatus -S output
        
    Returns:
        list: Structured Samba shares information
    """
    shares = []
    lines = shares_output.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if line and not line.startswith('Service') and not line.startswith('---'):
            parts = line.split()
            if len(parts) >= 2:
                share_info = {
                    "service": parts[0],
                    "pid": parts[1] if len(parts) > 1 else "",
                    "machine": parts[2] if len(parts) > 2 else "",
                    "connected_at": ' '.join(parts[3:]) if len(parts) > 3 else "",
                    "timestamp": time.time(),
                    "extractor": "SEA_Network"
                }
                shares.append(share_info)
    
    return shares