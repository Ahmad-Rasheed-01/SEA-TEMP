"""OS settings collection module.

This module handles collection of operating system settings including kernel parameters,
system limits, loaded modules, locale, and hardware information.
"""

import os
import re
from datetime import datetime
from infrastructure.general.system_utils import SystemUtils


def collect_os_settings():
    """
    Collect operating system settings.
    
    Returns:
        dict: OS settings data with structured parsing.
    """
    settings_data = {
        "collectionInfo": {
            "timestamp": datetime.now().isoformat(),
            "extractor": "SEA_osSettings"
        }
    }
    system_utils = SystemUtils()
    
    # Collect kernel parameters
    settings_data["kernel_parameters"] = _collect_kernel_parameters(system_utils)
    
    # Collect system limits
    settings_data["system_limits"] = _collect_system_limits(system_utils)
    
    # Collect loaded kernel modules
    settings_data["kernel_modules"] = _collect_kernel_modules(system_utils)
    
    # Collect system locale
    settings_data["locale"] = _collect_locale(system_utils)
    
    # Collect kernel version
    settings_data["kernel_version"] = _collect_kernel_version(system_utils)
    
    # Collect CPU info
    settings_data["cpu_info"] = _collect_cpu_info(system_utils)
    
    # Collect memory info
    settings_data["memory_info"] = _collect_memory_info(system_utils)
    
    # Collect disk usage
    settings_data["disk_usage"] = _collect_disk_usage(system_utils)
    
    # Collect mounted filesystems
    settings_data["mounts"] = _collect_mounts(system_utils)
    
    return settings_data


def _collect_kernel_parameters(system_utils):
    """Collect and parse kernel parameters from sysctl."""
    try:
        command = ["sysctl", "-a"]
        result = system_utils.run_command(command)
        
        parameters = {}
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    parameters[key.strip()] = value.strip()
        
        return {
            "command_used": " ".join(command),
            "entries": parameters,
            "count": len(parameters)
        }
    except Exception as e:
        return {"error": f"Failed to collect kernel parameters: {str(e)}"}


def _collect_system_limits(system_utils):
    """Collect and parse system limits from limits.conf."""
    try:
        command = ["cat", "/etc/security/limits.conf"]
        result = system_utils.run_command(command)
        
        limits = []
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    parts = line.split()
                    if len(parts) >= 4:
                        limits.append({
                            "domain": parts[0],
                            "type": parts[1],
                            "item": parts[2],
                            "value": parts[3],
                            "comment": " ".join(parts[4:]) if len(parts) > 4 else ""
                        })
        
        return {
            "command_used": " ".join(command),
            "entries": limits,
            "count": len(limits)
        }
    except Exception as e:
        return {"error": f"Failed to collect system limits: {str(e)}"}


def _collect_kernel_modules(system_utils):
    """Collect and parse loaded kernel modules."""
    try:
        command = ["lsmod"]
        result = system_utils.run_command(command)
        
        modules = []
        if result.get('success') and result.get('stdout'):
            lines = result['stdout'].strip().split('\n')
            # Skip header line
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 3:
                    used_by = parts[3] if len(parts) > 3 else ""
                    modules.append({
                        "name": parts[0],
                        "size": int(parts[1]) if parts[1].isdigit() else parts[1],
                        "used_count": int(parts[2]) if parts[2].isdigit() else parts[2],
                        "used_by": used_by.split(',') if used_by else []
                    })
        
        return {
            "command_used": " ".join(command),
            "entries": modules,
            "count": len(modules)
        }
    except Exception as e:
        return {"error": f"Failed to collect kernel modules: {str(e)}"}


def _collect_locale(system_utils):
    """Collect and parse system locale settings."""
    try:
        command = ["locale"]
        result = system_utils.run_command(command)
        
        locale_settings = {}
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    locale_settings[key.strip()] = value.strip().strip('"')
        
        return {
            "command_used": " ".join(command),
            "entries": locale_settings,
            "count": len(locale_settings)
        }
    except Exception as e:
        return {"error": f"Failed to collect locale: {str(e)}"}


def _collect_kernel_version(system_utils):
    """Collect and parse kernel version information."""
    try:
        command = ["uname", "-a"]
        result = system_utils.run_command(command)
        
        if result.get('success') and result.get('stdout'):
            parts = result['stdout'].strip().split()
            return {
                "command_used": " ".join(command),
                "kernel_name": parts[0] if len(parts) > 0 else "",
                "hostname": parts[1] if len(parts) > 1 else "",
                "kernel_release": parts[2] if len(parts) > 2 else "",
                "kernel_version": parts[3] if len(parts) > 3 else "",
                "machine": parts[4] if len(parts) > 4 else "",
                "processor": parts[5] if len(parts) > 5 else "",
                "hardware_platform": parts[6] if len(parts) > 6 else "",
                "operating_system": parts[7] if len(parts) > 7 else "",
                "full_output": result['stdout'].strip()
            }
        
        return {"error": "No kernel version output"}
    except Exception as e:
        return {"error": f"Failed to collect kernel version: {str(e)}"}


def _collect_cpu_info(system_utils):
    """Collect and parse CPU information from /proc/cpuinfo."""
    try:
        command = ["cat", "/proc/cpuinfo"]
        result = system_utils.run_command(command)
        
        cpus = []
        current_cpu = {}
        
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                line = line.strip()
                if not line:
                    if current_cpu:
                        cpus.append(current_cpu)
                        current_cpu = {}
                elif ':' in line:
                    key, value = line.split(':', 1)
                    current_cpu[key.strip()] = value.strip()
            
            # Add the last CPU if exists
            if current_cpu:
                cpus.append(current_cpu)
        
        return {
            "command_used": " ".join(command),
            "entries": cpus,
            "count": len(cpus)
        }
    except Exception as e:
        return {"error": f"Failed to collect CPU info: {str(e)}"}


def _collect_memory_info(system_utils):
    """Collect and parse memory information from /proc/meminfo."""
    try:
        command = ["cat", "/proc/meminfo"]
        result = system_utils.run_command(command)
        
        memory_info = {}
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Parse numeric values with units
                    if 'kB' in value:
                        numeric_value = value.replace('kB', '').strip()
                        memory_info[key] = {
                            "value": int(numeric_value) if numeric_value.isdigit() else numeric_value,
                            "unit": "kB",
                            "raw": value
                        }
                    else:
                        memory_info[key] = {
                            "value": value,
                            "unit": "",
                            "raw": value
                        }
        
        return {
            "command_used": " ".join(command),
            "entries": memory_info,
            "count": len(memory_info)
        }
    except Exception as e:
        return {"error": f"Failed to collect memory info: {str(e)}"}


def _collect_disk_usage(system_utils):
    """Collect and parse disk usage information."""
    try:
        command = ["df", "-h"]
        result = system_utils.run_command(command)
        
        filesystems = []
        if result.get('success') and result.get('stdout'):
            lines = result['stdout'].strip().split('\n')
            # Skip header line
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 6:
                    filesystems.append({
                        "filesystem": parts[0],
                        "size": parts[1],
                        "used": parts[2],
                        "available": parts[3],
                        "use_percent": parts[4],
                        "mounted_on": parts[5]
                    })
        
        return {
            "command_used": " ".join(command),
            "entries": filesystems,
            "count": len(filesystems)
        }
    except Exception as e:
        return {"error": f"Failed to collect disk usage: {str(e)}"}


def _collect_mounts(system_utils):
    """Collect and parse mounted filesystems."""
    try:
        command = ["cat", "/proc/mounts"]
        result = system_utils.run_command(command)
        
        mounts = []
        if result.get('success') and result.get('stdout'):
            for line in result['stdout'].strip().split('\n'):
                parts = line.split()
                if len(parts) >= 6:
                    mounts.append({
                        "device": parts[0],
                        "mount_point": parts[1],
                        "filesystem_type": parts[2],
                        "options": parts[3].split(','),
                        "dump": parts[4],
                        "pass": parts[5]
                    })
        
        return {
            "command_used": " ".join(command),
            "entries": mounts,
            "count": len(mounts)
        }
    except Exception as e:
        return {"error": f"Failed to collect mounts: {str(e)}"}