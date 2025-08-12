"""Applied patches data collection module.

This module handles collection of applied system patches information
from dpkg logs, including both regular and compressed log files.
"""

import os
import glob
import gzip
import re
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils


def collect_applied_patches():
    """
    Collect information about applied system patches from dpkg logs.
    Returns structured data with dpkgLogsMetadata section containing file metadata and summary,
    plus separate sections for installRecords, upgradeRecords, and removeRecords.
    
    Returns:
        dict: Structured patches data following SEA collector pattern.
    """
    
    patches_data = {
        "dpkgLogsMetadata": {
            "collectionMetadata": {
                "timestamp": datetime.now().timestamp(),
                "extractor": "SEA_Patches",
                "version": "1.0.0"
            },
            "files": [],
            "summary": {
                "total_installs": 0,
                "total_upgrades": 0,
                "total_removes": 0,
                "log_files_processed": 0,
                "total_files_found": 0,
                "total_compressed_files": 0,
                "total_regular_files": 0,
                "total_size_bytes": 0
            }
        },
        "installRecords": [],
        "upgradeRecords": [],
        "removeRecords": []
    }
    
    system_utils = SystemUtils()
    
    try:
        # Find all dpkg log files (regular and compressed)
        log_files = _find_dpkg_log_files()
        patches_data["dpkgLogsMetadata"]["summary"]["total_files_found"] = len(log_files)
        
        for log_file in log_files:
            try:
                log_data = _process_dpkg_log_file(log_file, system_utils)
                if log_data:
                    # Add file metadata to dpkgLogsMetadata
                    file_metadata = {
                        "file_path": log_data["file_path"],
                        "file_size": log_data["file_size"],
                        "is_compressed": log_data["is_compressed"],
                        "processed": log_data["processed"],
                        "install_count": len(log_data.get("install_records", [])),
                        "upgrade_count": len(log_data.get("upgrade_records", [])),
                        "remove_count": len(log_data.get("remove_records", []))
                    }
                    
                    if "error" in log_data:
                        file_metadata["error"] = log_data["error"]
                    
                    patches_data["dpkgLogsMetadata"]["files"].append(file_metadata)
                    
                    # Aggregate records by type into separate sections
                    patches_data["installRecords"].extend(log_data.get("install_records", []))
                    patches_data["upgradeRecords"].extend(log_data.get("upgrade_records", []))
                    patches_data["removeRecords"].extend(log_data.get("remove_records", []))
                    
                    # Update summary statistics
                    if log_data["processed"]:
                        patches_data["dpkgLogsMetadata"]["summary"]["log_files_processed"] += 1
                        patches_data["dpkgLogsMetadata"]["summary"]["total_size_bytes"] += log_data["file_size"]
                        
                        if log_data["is_compressed"]:
                            patches_data["dpkgLogsMetadata"]["summary"]["total_compressed_files"] += 1
                        else:
                            patches_data["dpkgLogsMetadata"]["summary"]["total_regular_files"] += 1
                    
            except Exception as e:
                patches_data["dpkgLogsMetadata"]["files"].append({
                    "file_path": log_file,
                    "error": str(e),
                    "processed": False,
                    "file_size": 0,
                    "is_compressed": log_file.endswith('.gz'),
                    "install_count": 0,
                    "upgrade_count": 0,
                    "remove_count": 0
                })
        
        # Update summary counts
        patches_data["dpkgLogsMetadata"]["summary"]["total_installs"] = len(patches_data["installRecords"])
        patches_data["dpkgLogsMetadata"]["summary"]["total_upgrades"] = len(patches_data["upgradeRecords"])
        patches_data["dpkgLogsMetadata"]["summary"]["total_removes"] = len(patches_data["removeRecords"])
        
        # Sort records by timestamp (newest first)
        patches_data["installRecords"].sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        patches_data["upgradeRecords"].sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        patches_data["removeRecords"].sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        return patches_data
        
    except Exception as e:
        # Return error in structured format following SEA pattern
        return {
            "dpkgLogsMetadata": {
                "collectionMetadata": {
                    "timestamp": datetime.now().timestamp(),
                    "extractor": "SEA_Patches",
                    "version": "1.0.0"
                },
                "files": [],
                "summary": {
                    "total_installs": 0,
                    "total_upgrades": 0,
                    "total_removes": 0,
                    "log_files_processed": 0,
                    "total_files_found": 0,
                    "total_compressed_files": 0,
                    "total_regular_files": 0,
                    "total_size_bytes": 0
                }
            },
            "collectionError": {
                "error": str(e),
                "timestamp": datetime.now().timestamp()
            },
            "installRecords": [],
            "upgradeRecords": [],
            "removeRecords": []
        }


def _find_dpkg_log_files():
    """
    Find all dpkg log files in /var/log/.
    
    Returns:
        list: List of dpkg log file paths.
    """
    log_files = []
    dpkg_log_dir = "/var/log"
    
    if not os.path.exists(dpkg_log_dir):
        return log_files
    
    # Find regular dpkg.log files
    log_pattern = os.path.join(dpkg_log_dir, "dpkg.log*")
    log_files.extend(glob.glob(log_pattern))
    
    # Sort files to process in order (newest first)
    log_files.sort(reverse=True)
    
    return log_files


def _process_dpkg_log_file(log_file, system_utils):
    """
    Process a single dpkg log file and extract structured data.
    
    Args:
        log_file (str): Path to the log file.
        system_utils (SystemUtils): System utilities instance.
        
    Returns:
        dict: Processed log data.
    """
    log_data = {
        "file_path": log_file,
        "file_size": 0,
        "is_compressed": log_file.endswith('.gz'),
        "install_records": [],
        "upgrade_records": [],
        "remove_records": [],
        "processed": True
    }
    
    try:
        # Get file size
        if os.path.exists(log_file):
            log_data["file_size"] = os.path.getsize(log_file)
        
        # Read file content based on compression
        if log_data["is_compressed"]:
            content = _read_compressed_log(log_file, system_utils)
        else:
            content = _read_regular_log(log_file, system_utils)
        
        if content:
            # Parse log entries
            _parse_dpkg_log_content(content, log_data, log_file)
            
    except Exception as e:
        log_data["error"] = str(e)
        log_data["processed"] = False
    
    return log_data


def _read_compressed_log(log_file, system_utils):
    """
    Read compressed dpkg log file using zgrep.
    
    Args:
        log_file (str): Path to compressed log file.
        system_utils (SystemUtils): System utilities instance.
        
    Returns:
        str: Log file content.
    """
    # Use zgrep to read compressed files
    result = system_utils.run_command(["zgrep", "-E", "(install|upgrade|remove)", log_file])
    if result['success']:
        return result['stdout']
    return ""


def _read_regular_log(log_file, system_utils):
    """
    Read regular dpkg log file using grep.
    
    Args:
        log_file (str): Path to regular log file.
        system_utils (SystemUtils): System utilities instance.
        
    Returns:
        str: Log file content.
    """
    # Use grep to filter relevant entries
    result = system_utils.run_command(["grep", "-E", "(install|upgrade|remove)", log_file])
    if result['success']:
        return result['stdout']
    return ""


def _parse_dpkg_log_content(content, log_data, source_file):
    """
    Parse dpkg log content and extract structured records.
    
    Args:
        content (str): Log file content.
        log_data (dict): Log data dictionary to populate.
        source_file (str): Path to the source log file.
    """
    if not content:
        return
    
    # Regex pattern to match dpkg log entries
    # Format: YYYY-MM-DD HH:MM:SS action package:arch old_version new_version
    pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (install|upgrade|remove) ([^\s]+) ([^\s]+) ([^\s]+)(?:\s+([^\s]+))?'
    
    lines = content.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        match = re.match(pattern, line)
        if match:
            timestamp = match.group(1)
            action = match.group(2)
            package = match.group(3)
            old_version = match.group(4)
            new_version = match.group(5)
            
            # Convert timestamp to Unix timestamp for consistency
            try:
                dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
                unix_timestamp = dt.timestamp()
            except ValueError:
                unix_timestamp = timestamp  # Keep original if parsing fails
            
            # Parse package name and architecture
            if ":" in package:
                package_name, arch = package.split(":", 1)
            else:
                package_name = package
                arch = None
            
            # Create base record with common fields
            base_record = {
                "timestamp": unix_timestamp,
                #"timestamp_readable": timestamp,
                "action": action,
                "package": package,
                "package_name": package_name,
                "architecture": arch,
                "source_file": source_file
            }
            
            # Add to appropriate category with specific fields
            if action == "install":
                record = base_record.copy()
                record["version"] = new_version if new_version != "<none>" else None
                log_data["install_records"].append(record)
            elif action == "upgrade":
                record = base_record.copy()
                record["old_version"] = old_version if old_version != "<none>" else None
                record["new_version"] = new_version if new_version != "<none>" else None
                log_data["upgrade_records"].append(record)
            elif action == "remove":
                record = base_record.copy()
                record["version"] = old_version if old_version != "<none>" else None
                log_data["remove_records"].append(record)
