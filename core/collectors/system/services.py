"""System services collection module.

This module handles collection of system services information including systemd
and upstart services with structured parsing.
"""

import os
from infrastructure.general.system_utils import SystemUtils


def collect_services():
    """
    Collect information about system services.
    
    Returns:
        dict: Services data with structured parsing.
    """
    services_data = {}
    system_utils = SystemUtils()
    
    try:
        # Get systemd services if available
        systemd_output = system_utils.run_command(["systemctl", "list-units", "--type=service", "--all"])
        if systemd_output['success']:
            services_data["systemdServices"] = _parse_systemd_services(systemd_output)
        
        # Get upstart services if available
        if os.path.exists("/etc/init"):
            upstart_output = system_utils.run_command(["ls", "-la", "/etc/init/"])
            if upstart_output['success']:
                services_data["upstartServices"] = _parse_upstart_services(upstart_output)
        
    except Exception as e:
        services_data["error"] = str(e)
    
    return services_data


def _parse_systemd_services(systemd_output):
    """
    Parse systemd services output into structured format.
    
    Args:
        systemd_output (dict): Raw systemd command output.
        
    Returns:
        dict: Structured systemd services data.
    """
    try:
        services = []
        lines = systemd_output['stdout'].strip().split('\n')
        
        # Skip header line and process service entries
        for line in lines[1:]:
            if line.strip() and not line.startswith('UNIT'):
                parts = line.split()
                if len(parts) >= 4:
                    # Filter out footer/legend lines that don't represent actual services
                    if (parts[0].endswith('.service') or 
                        (parts[0] not in ['Legend:', 'ACTIVE', 'SUB', 'To'] and 
                         not parts[0].isdigit() and 
                         parts[1] in ['loaded', 'not-found', 'bad-setting', 'error', 'masked'])):
                        service = {
                            "unit": parts[0],
                            "load_state": parts[1],
                            "active_state": parts[2],
                            "sub_state": parts[3],
                            "description": " ".join(parts[4:]) if len(parts) > 4 else ""
                        }
                        services.append(service)
        
        return {
            "extractor": "SEA_Services",
            "command_used": "systemctl list-units --type=service --all",
            "services": services,
            "total_count": len(services),
            "active_count": len([s for s in services if s["active_state"] == "active"]),
            "inactive_count": len([s for s in services if s["active_state"] == "inactive"]),
            "failed_count": len([s for s in services if s["active_state"] == "failed"])
        }
    except Exception as e:
        return {
            "error": f"Failed to parse systemd services: {str(e)}",
            "raw_output": systemd_output
        }


def _parse_upstart_services(upstart_output):
    """
    Parse upstart services directory listing into structured format.
    
    Args:
        upstart_output (dict): Raw upstart directory listing output.
        
    Returns:
        dict: Structured upstart services data.
    """
    try:
        services = []
        lines = upstart_output['stdout'].strip().split('\n')
        
        for line in lines:
            if line.strip() and not line.startswith('total'):
                parts = line.split()
                if len(parts) >= 9 and parts[8].endswith('.conf'):
                    service = {
                        "name": parts[8].replace('.conf', ''),
                        "permissions": parts[0],
                        "owner": parts[2],
                        "group": parts[3],
                        "size": parts[4],
                        "modified_date": " ".join(parts[5:8]),
                        "config_file": parts[8]
                    }
                    services.append(service)
        
        return {
            "extractor": "SEA_Services",
            "command_used": "ls -la /etc/init/",
            "services": services,
            "total_count": len(services)
        }
    except Exception as e:
        return {
            "error": f"Failed to parse upstart services: {str(e)}",
            "raw_output": upstart_output
        }