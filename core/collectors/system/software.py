"""Installed software collection module.

This module handles collection of installed software information from
Debian-based package managers, specifically dpkg for apt-based systems.
Provides structured parsing of package information including status,
name, version, architecture, and description.
"""

from infrastructure.general.system_utils import SystemUtils
import re


def collect_installed_software():
    """
    Collect information about installed software.
    
    Returns:
        dict: Installed software data with parsed package information.
    """
    software_data = {}
    system_utils = SystemUtils()
    
    try:
        # Try apt package manager (Debian/Ubuntu)
        dpkg_output = system_utils.run_command(["dpkg", "-l"])
        if dpkg_output['success']:
            software_data["dpkgPackages"] = _parse_dpkg_packages(dpkg_output)
        
    except Exception as e:
        software_data["error"] = str(e)
    
    return software_data


def _parse_dpkg_packages(dpkg_output):
    """
    Parse dpkg -l output into structured format.
    
    Args:
        dpkg_output (dict): Raw dpkg command output
        
    Returns:
        dict: Structured package data with statistics and package list
    """
    parsed_data = {
        "extractor": "SEA_Software",
        "command_used": "dpkg -l",
        "packages": [],
        "statistics": {
            "total_packages": 0,
            "installed_packages": 0,
            "removed_packages": 0,
            "unpacked_packages": 0,
            "other_status": 0
        },
        "raw_output": dpkg_output
    }
    
    if not dpkg_output.get('stdout'):
        return parsed_data
    
    lines = dpkg_output['stdout'].strip().split('\n')
    
    # Skip header lines (usually first 5 lines contain headers and separators)
    data_lines = []
    for i, line in enumerate(lines):
        if line.startswith('ii ') or line.startswith('rc ') or line.startswith('un ') or line.startswith('hi '):
            data_lines = lines[i:]
            break
    
    for line in data_lines:
        if not line.strip():
            continue
            
        # Parse dpkg -l format: Status Name Version Architecture Description
        # Status is 3 characters: desired action, package status, error flag
        parts = line.split(None, 4)  # Split into max 5 parts
        
        if len(parts) >= 4:
            status = parts[0]
            name = parts[1]
            version = parts[2]
            architecture = parts[3]
            description = parts[4] if len(parts) > 4 else ""
            
            # Parse status codes
            desired_action = status[0] if len(status) > 0 else 'u'
            package_status = status[1] if len(status) > 1 else 'n'
            error_flag = status[2] if len(status) > 2 else ' '
            
            package_info = {
                "name": name,
                "version": version,
                "architecture": architecture,
                "description": description.strip(),
                "status": {
                    "raw": status,
                    "desired_action": _get_desired_action_description(desired_action),
                    "package_status": _get_package_status_description(package_status),
                    "error_flag": _get_error_flag_description(error_flag)
                }
            }
            
            parsed_data["packages"].append(package_info)
            
            # Update statistics
            parsed_data["statistics"]["total_packages"] += 1
            
            if package_status == 'i':  # installed
                parsed_data["statistics"]["installed_packages"] += 1
            elif package_status == 'c':  # removed but config files remain
                parsed_data["statistics"]["removed_packages"] += 1
            elif package_status == 'u':  # unpacked
                parsed_data["statistics"]["unpacked_packages"] += 1
            else:
                parsed_data["statistics"]["other_status"] += 1
    
    return parsed_data


def _get_desired_action_description(code):
    """
    Get description for desired action code.
    
    Args:
        code (str): Single character desired action code
        
    Returns:
        str: Human-readable description
    """
    descriptions = {
        'u': 'unknown',
        'i': 'install',
        'h': 'hold',
        'r': 'remove',
        'p': 'purge'
    }
    return descriptions.get(code, f'unknown({code})')


def _get_package_status_description(code):
    """
    Get description for package status code.
    
    Args:
        code (str): Single character package status code
        
    Returns:
        str: Human-readable description
    """
    descriptions = {
        'n': 'not-installed',
        'c': 'config-files',
        'h': 'half-installed',
        'u': 'unpacked',
        'f': 'half-configured',
        'w': 'triggers-awaited',
        't': 'triggers-pending',
        'i': 'installed'
    }
    return descriptions.get(code, f'unknown({code})')


def _get_error_flag_description(code):
    """
    Get description for error flag code.
    
    Args:
        code (str): Single character error flag code
        
    Returns:
        str: Human-readable description
    """
    descriptions = {
        ' ': 'ok',
        'r': 'reinst-required'
    }
    return descriptions.get(code, f'unknown({code})')