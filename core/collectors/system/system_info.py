#!/usr/bin/env python3
"""
System Information Collector

This module collects basic system information including kernel modules,
block devices, environment variables, uptime, and CPU information.
All command outputs are parsed into structured formats.
"""

import time
import datetime
import socket
import locale
import platform
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from __init__ import VERSION

logger = get_logger()


def _parse_lsmod_output(lsmod_output):
    """
    Parse lsmod command output into structured format.
    
    Args:
        lsmod_output (str): Raw lsmod command output
        
    Returns:
        list: Structured kernel module information
    """
    modules = []
    if not lsmod_output:
        return modules
        
    lines = lsmod_output.strip().split('\n')
    # Skip header line
    for line in lines[1:]:
        if line.strip():
            parts = line.split()
            if len(parts) >= 3:
                used_by = parts[3] if len(parts) > 3 else ""
                module_info = {
                    "name": parts[0],
                    "size": int(parts[1]) if parts[1].isdigit() else parts[1],
                    "used_count": int(parts[2]) if parts[2].isdigit() else parts[2],
                    "used_by": used_by.split(',') if used_by else [],
                    "timestamp": time.time()
                }
                modules.append(module_info)
    return modules


def _parse_lsblk_output(lsblk_output):
    """
    Parse lsblk command output into structured format.
    
    Args:
        lsblk_output (str): Raw lsblk command output
        
    Returns:
        list: Structured block device information
    """
    devices = []
    if not lsblk_output:
        return devices
        
    lines = lsblk_output.strip().split('\n')
    # Skip header line
    for line in lines[1:]:
        if line.strip():
            parts = line.split()
            if len(parts) >= 6:
                device_info = {
                    "name": parts[0],
                    "maj_min": parts[1],
                    "rm": parts[2] == "1",
                    "size": parts[3],
                    "ro": parts[4] == "1",
                    "type": parts[5],
                    "mountpoint": parts[6] if len(parts) > 6 else "",
                    "timestamp": time.time()
                }
                devices.append(device_info)
    return devices


def _parse_env_output(env_output):
    """
    Parse env command output into structured format.
    
    Args:
        env_output (str): Raw env command output
        
    Returns:
        dict: Structured environment variables
    """
    env_vars = {}
    if not env_output:
        return env_vars
        
    lines = env_output.strip().split('\n')
    for line in lines:
        if line.strip() and '=' in line:
            key, value = line.split('=', 1)
            env_vars[key] = value
    return env_vars


def _parse_uptime_output(uptime_output):
    """
    Parse uptime command output into structured format.
    
    Args:
        uptime_output (str): Raw uptime command output
        
    Returns:
        dict: Structured uptime information
    """
    uptime_info = {
        "raw_output": uptime_output,
        "timestamp": time.time()
    }
    
    if not uptime_output:
        return uptime_info
        
    # Parse uptime format: " 10:30:00 up  1:23,  2 users,  load average: 0.52, 0.58, 0.59"
    try:
        parts = uptime_output.strip().split(',')
        if len(parts) >= 3:
            # Extract load averages
            load_part = parts[-1].strip()
            if 'load average:' in load_part:
                load_values = load_part.split('load average:')[1].strip().split()
                uptime_info["load_average"] = {
                    "1min": float(load_values[0].rstrip(',')) if len(load_values) > 0 else 0.0,
                    "5min": float(load_values[1].rstrip(',')) if len(load_values) > 1 else 0.0,
                    "15min": float(load_values[2]) if len(load_values) > 2 else 0.0
                }
            
            # Extract user count
            user_part = parts[-2].strip()
            if 'user' in user_part:
                user_count = user_part.split()[0]
                uptime_info["users"] = int(user_count) if user_count.isdigit() else 0
                
    except (ValueError, IndexError) as e:
        logger.warning(f"Failed to parse uptime output: {e}")
        
    return uptime_info


def _parse_cpuinfo_output(cpuinfo_output):
    """
    Parse /proc/cpuinfo output into structured format.
    
    Args:
        cpuinfo_output (str): Raw cpuinfo content
        
    Returns:
        dict: Structured CPU information
    """
    cpu_info = {
        "processors": [],
        "summary": {},
        "timestamp": time.time()
    }
    
    if not cpuinfo_output:
        return cpu_info
        
    processors = cpuinfo_output.strip().split('\n\n')
    
    for proc_block in processors:
        if proc_block.strip():
            processor = {}
            lines = proc_block.strip().split('\n')
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip().replace(' ', '_')
                    value = value.strip()
                    processor[key] = value
                    
            if processor:
                cpu_info["processors"].append(processor)
    
    # Create summary information
    if cpu_info["processors"]:
        first_proc = cpu_info["processors"][0]
        cpu_info["summary"] = {
            "processor_count": len(cpu_info["processors"]),
            "model_name": first_proc.get("model_name", ""),
            "vendor_id": first_proc.get("vendor_id", ""),
            "cpu_family": first_proc.get("cpu_family", ""),
            "model": first_proc.get("model", ""),
            "stepping": first_proc.get("stepping", ""),
            "cpu_mhz": first_proc.get("cpu_mhz", ""),
            "cache_size": first_proc.get("cache_size", "")
        }
    
    return cpu_info


def collect_system_info():
    """
    Collect basic system information with structured parsing.
    
    Returns:
        dict: Dictionary containing structured system information
    """
    system_utils = SystemUtils()
    
    # Generate comprehensive collection metadata
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    hostname = socket.gethostname()
    
    # Get timezone information
    try:
        timezone_name = time.tzname[0] if time.daylight == 0 else time.tzname[1]
        timezone_offset = time.timezone if time.daylight == 0 else time.altzone
        timezone_offset_hours = -timezone_offset // 3600
        timezone_offset_minutes = (-timezone_offset % 3600) // 60
        timezone_offset_str = f"{timezone_offset_hours:+03d}:{timezone_offset_minutes:02d}"
    except Exception as e:
        logger.warning(f"Failed to get timezone info: {e}")
        timezone_name = "Unknown"
        timezone_offset_str = "+00:00"
    
    # Get locale information
    try:
        system_locale = locale.getdefaultlocale()
        locale_language = system_locale[0] if system_locale[0] else "Unknown"
        locale_encoding = system_locale[1] if system_locale[1] else "Unknown"
    except Exception as e:
        logger.warning(f"Failed to get locale info: {e}")
        locale_language = "Unknown"
        locale_encoding = "Unknown"
    
    # Get platform information
    try:
        platform_info = {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor() or "Unknown"
        }
    except Exception as e:
        logger.warning(f"Failed to get platform info: {e}")
        platform_info = {
            "system": "Unknown",
            "release": "Unknown",
            "version": "Unknown",
            "machine": "Unknown",
            "processor": "Unknown"
        }
    
    system_data = {
        "collectionMetadata": {
            "timestamp": timestamp,
            "hostname": hostname,
            "version": VERSION,
            "collection_directory": f"sea_collection_{hostname}_{timestamp}",
            "output_format": "directory_structure",
            "versionSEA": VERSION,
            "timezone": {
                "name": timezone_name,
                "offset": timezone_offset_str,
                "unix_timestamp": int(time.time())
            },
            "locale": {
                "language": locale_language,
                "encoding": locale_encoding
            },
            "platform": platform_info
        }
    }
    
    try:
        logger.info("Starting system information collection")
        
        # Get kernel modules
        lsmod_result = system_utils.run_command(["lsmod"])
        if lsmod_result.get('success') and lsmod_result.get('stdout'):
            parsed_modules = _parse_lsmod_output(lsmod_result['stdout'])
            system_data["kernelModules"] = {
                "command_used": " ".join(lsmod_result.get('command', [])),
                "modules": parsed_modules,
                "count": len(parsed_modules),
                "timestamp": time.time()
            }
        else:
            system_data["kernelModules"] = {
                "error": "Failed to collect kernel modules",
                "timestamp": time.time()
            }
        
        # Get block devices
        lsblk_result = system_utils.run_command(["lsblk"])
        if lsblk_result.get('success') and lsblk_result.get('stdout'):
            parsed_devices = _parse_lsblk_output(lsblk_result['stdout'])
            system_data["blockDevices"] = {
                "command_used": " ".join(lsblk_result.get('command', [])),
                "devices": parsed_devices,
                "count": len(parsed_devices),
                "timestamp": time.time()
            }
        else:
            system_data["blockDevices"] = {
                "error": "Failed to collect block devices",
                "timestamp": time.time()
            }
        
        # Get environment variables
        env_result = system_utils.run_command(["env"])
        if env_result.get('success') and env_result.get('stdout'):
            parsed_env = _parse_env_output(env_result['stdout'])
            system_data["environmentVariables"] = {
                "command_used": " ".join(env_result.get('command', [])),
                "variables": parsed_env,
                "count": len(parsed_env),
                "timestamp": time.time()
            }
        else:
            system_data["environmentVariables"] = {
                "error": "Failed to collect environment variables",
                "timestamp": time.time()
            }
        
        # Get uptime
        uptime_result = system_utils.run_command(["uptime"])
        if uptime_result.get('success') and uptime_result.get('stdout'):
            system_data["systemUptime"] = {
                "command_used": " ".join(uptime_result.get('command', [])),
                "uptime_info": _parse_uptime_output(uptime_result['stdout']),
                "timestamp": time.time()
            }
        else:
            system_data["systemUptime"] = {
                "error": "Failed to collect uptime information",
                "timestamp": time.time()
            }
        
        # Get CPU information
        cpuinfo_result = system_utils.run_command(["cat", "/proc/cpuinfo"])
        if cpuinfo_result.get('success') and cpuinfo_result.get('stdout'):
            system_data["cpuInformation"] = {
                "command_used": " ".join(cpuinfo_result.get('command', [])),
                "cpu_info": _parse_cpuinfo_output(cpuinfo_result['stdout']),
                "timestamp": time.time()
            }
        else:
            system_data["cpuInformation"] = {
                "error": "Failed to collect CPU information",
                "timestamp": time.time()
            }
        
        logger.info("System information collection completed successfully")
        
    except Exception as e:
        error_msg = f"Error in system information collection: {str(e)}"
        system_data["collectionError"] = {
            "error": error_msg,
            "timestamp": time.time()
        }
        logger.error(error_msg)
    
    return system_data