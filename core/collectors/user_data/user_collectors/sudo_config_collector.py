#!/usr/bin/env python3
"""
Sudo Configuration Collector

This module handles collection and parsing of sudo configuration data.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_sudo_config_data(system_utils):
    """
    Collect sudo configuration information with structured parsing and metadata.
    Returns parsed structured data related to privilege assignment and management with command metadata.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Sudo configuration information with structured parsed data and metadata
    """
    sudo_data = {}
    
    try:
        logger.info("Collecting sudo configuration data")
        
        # Get sudoers file with metadata
        sudoers = system_utils.run_command(["cat", "/etc/sudoers"])
        sudo_data["sudoersRules"] = {
            "success": sudoers.get('success', False),
            "command": sudoers.get('command', ["cat", "/etc/sudoers"]),
            "execution_time": sudoers.get('execution_time'),
            "return_code": sudoers.get('return_code'),
            "timestamp": time.time(),
            "extractor": "SEA_Users"
        }
        
        if sudoers.get('success'):
            sudo_data["sudoersRules"]["data"] = _parse_sudoers_file(sudoers.get('stdout', ''))
        else:
            sudo_data["sudoersRules"]["error"] = sudoers.get('stderr', 'Unknown error')
            sudo_data["sudoersRules"]["data"] = []
            logger.warning(f"Failed to read sudoers file: {sudoers.get('stderr', 'Unknown error')}")
        
        # Get sudoers.d directory contents and parse files recursively
        sudoers_d = system_utils.run_command(["find", "/etc/sudoers.d/", "-type", "f", "-exec", "ls", "-la", "{}", ";"])
        sudo_data["sudoersDFiles"] = {
            "success": sudoers_d.get('success', False),
            "command": sudoers_d.get('command', ["find", "/etc/sudoers.d/", "-type", "f", "-exec", "ls", "-la", "{}", ";"]),
            "execution_time": sudoers_d.get('execution_time'),
            "return_code": sudoers_d.get('return_code'),
            "timestamp": time.time(),
            "extractor": "SEA_Users"
        }
        
        if sudoers_d.get('success'):
            sudo_data["sudoersDFiles"]["data"] = _parse_sudoers_d_files(sudoers_d.get('stdout', ''), system_utils)
        else:
            sudo_data["sudoersDFiles"]["error"] = sudoers_d.get('stderr', 'Unknown error')
            sudo_data["sudoersDFiles"]["data"] = []
            logger.warning(f"Failed to list sudoers.d directory: {sudoers_d.get('stderr', 'Unknown error')}")
        
        
        return sudo_data
        
    except Exception as e:
        error_msg = f"Error in sudo configuration collection: {str(e)}"
        logger.error(error_msg)
        return {
            "sudoersRules": {
                "success": False,
                "error": error_msg,
                "data": [],
                "timestamp": time.time(),
                "extractor": "SEA_Users"
            },
            "sudoersDirectoryFiles": {
                "success": False,
                "error": error_msg,
                "data": [],
                "timestamp": time.time(),
                "extractor": "SEA_Users"
            }
        }


def _parse_sudoers_file(sudoers_content):
    """
    Parse sudoers file content into structured format focusing on privilege assignment.
    
    Args:
        sudoers_content (str): Raw sudoers file content
        
    Returns:
        list: Structured sudoers rules information with detailed privilege data
    """
    sudo_rules = []
    lines = sudoers_content.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#'):
            # Parse privilege assignment rules
            if '=' in line:
                parts = line.split('=')
                if len(parts) >= 2:
                    left_side = parts[0].strip()
                    right_side = '='.join(parts[1:]).strip()
                    
                    # Parse left side: entity_name HOST_SPEC
                    # Handle both "user HOST" and "%group HOST" formats
                    is_group = left_side.startswith('%')
                    
                    # Split by whitespace to separate entity from host
                    left_parts = left_side.split()
                    if len(left_parts) >= 2:
                        # Format: entity HOST
                        entity_part = left_parts[0]
                        host_spec = left_parts[1]
                    else:
                        # Format: entity (no explicit host, defaults to ALL)
                        entity_part = left_parts[0] if left_parts else left_side
                        host_spec = "ALL"
                    
                    # Extract entity name (remove % for groups)
                    entity_name = entity_part[1:] if is_group else entity_part
                    command_spec = right_side
                    
                    # Analyze command specification for privileges
                    # Check if it allows all commands (ends with ALL or contains ) ALL)
                    allows_all_commands = (
                        command_spec.strip().endswith(' ALL') or 
                        command_spec.strip().endswith(')ALL') or
                        command_spec.strip() == 'ALL' or
                        ') ALL' in command_spec
                    )
                    
                    rule_info = {
                        "entityName": entity_name,
                        "entityType": "group" if is_group else "user",
                        "hostSpecification": host_spec,
                        "commandSpecification": command_spec,
                        "requiresPassword": "NOPASSWD" not in right_side,
                        "allowsAllCommands": allows_all_commands,
                        "allowsAllHosts": "ALL" in host_spec,
                        "privilegeLevel": "full" if allows_all_commands else "limited",
                        "rawRule": line
                    }
                    sudo_rules.append(rule_info)
            
            # Parse default settings that affect privilege behavior
            elif line.startswith('Defaults'):
                default_parts = line.split(None, 1)
                if len(default_parts) > 1:
                    setting = default_parts[1]
                    rule_info = {
                        "entityName": "system",
                        "entityType": "default_setting",
                        "setting": setting,
                        "affectsAuthentication": any(keyword in setting.lower() for keyword in ['passwd', 'auth', 'timeout']),
                        "affectsSecurity": any(keyword in setting.lower() for keyword in ['secure', 'log', 'env']),
                        "rawRule": line
                    }
                    sudo_rules.append(rule_info)
    
    return sudo_rules


def _parse_sudoers_d_files(find_output, system_utils):
    """
    Parse find output for sudoers.d files and recursively examine their contents.
    Focus on privilege configuration files and their rules.
    
    Args:
        find_output (str): Raw find command output with ls details
        system_utils: SystemUtils instance for reading file contents
        
    Returns:
        list: Structured sudoers.d files information with privilege context and rules
    """
    sudoers_files = []
    lines = find_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('total'):
            parts = line.split()
            if len(parts) >= 9 and not parts[0].startswith('d'):  # File entries only
                file_path = parts[8] if parts[8].startswith('/') else f"/etc/sudoers.d/{parts[8]}"
                file_name = file_path.split('/')[-1]
                
                file_info = {
                    "fileName": file_name,
                    "filePath": file_path,
                    "owner": parts[2],
                    "group": parts[3],
                    "permissions": parts[0],
                    "isReadableByOthers": parts[0][7] == 'r',
                    "isWritableByGroup": parts[0][5] == 'w',
                    "isExecutable": 'x' in parts[0],
                    "configType": "additional_sudo_rules",
                    "securityRisk": parts[0][7] != '-' or parts[0][5] == 'w',  # Readable by others or writable by group
                    "rules": []
                }
                
                # Read and parse the file content for rules
                try:
                    file_content = system_utils.run_command(["cat", file_path])
                    if file_content.get('success'):
                        file_info["rules"] = _parse_sudoers_file(file_content.get('stdout', ''))
                        logger.info(f"Successfully parsed rules from {file_path}")
                    else:
                        logger.warning(f"Failed to read sudoers.d file {file_path}: {file_content.get('stderr', 'Unknown error')}")
                except Exception as e:
                    logger.error(f"Error reading sudoers.d file {file_path}: {str(e)}")
                
                sudoers_files.append(file_info)
    
    return sudoers_files


def _parse_sudoers_directory(ls_output):
    """
    Legacy function - kept for backward compatibility.
    Parse ls -la /etc/sudoers.d/ output into structured format.
    Focus on privilege configuration files.
    
    Args:
        ls_output (str): Raw ls command output
        
    Returns:
        list: Structured sudoers.d files information with privilege context
    """
    sudoers_files = []
    lines = ls_output.strip().split('\n')
    
    for line in lines:
        if line.strip() and not line.startswith('total'):
            parts = line.split()
            if len(parts) >= 9 and not parts[0].startswith('d'):  # File entries only
                file_info = {
                    "fileName": parts[8],
                    "filePath": f"/etc/sudoers.d/{parts[8]}",
                    "owner": parts[2],
                    "group": parts[3],
                    "permissions": parts[0],
                    "isReadableByOthers": parts[0][7] == 'r',
                    "isWritableByGroup": parts[0][5] == 'w',
                    "isExecutable": 'x' in parts[0],
                    "configType": "additional_sudo_rules",
                    "securityRisk": parts[0][7] != '-' or parts[0][5] == 'w'  # Readable by others or writable by group
                }
                sudoers_files.append(file_info)
    
    return sudoers_files