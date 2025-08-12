"""Triggered tasks data collection module.

This module handles collection of triggered tasks information including
systemd timers, cron jobs, path units, and inotify watches.
"""

import os
from infrastructure.general.system_utils import SystemUtils
from infrastructure.utils.general import run_command


def parse_systemd_timers(output):
    """
    Parse systemctl list-timers output into structured data.
    
    Args:
        output (str): Raw output from systemctl list-timers command
        
    Returns:
        list: List of parsed timer objects
    """
    timers = []
    lines = output.strip().split('\n')
    
    # Skip header lines and empty lines
    data_lines = [line for line in lines if line.strip() and not line.startswith('NEXT') and not line.startswith('---')]
    
    for line in data_lines:
        # Skip summary lines at the end
        if 'timers listed' in line.lower() or line.strip() == '':
            continue
            
        parts = line.split()
        if len(parts) >= 4:
            timer = {
                'next': parts[0] if parts[0] != 'n/a' else None,
                'left': parts[1] if parts[1] != 'n/a' else None,
                'last': parts[2] if parts[2] != 'n/a' else None,
                'passed': parts[3] if parts[3] != 'n/a' else None,
                'unit': parts[4] if len(parts) > 4 else None,
                'activates': ' '.join(parts[5:]) if len(parts) > 5 else None
            }
            timers.append(timer)
    
    return timers

def collect_triggered_tasks():
    """
    Collect information about triggered tasks.
    
    Returns:
        dict: Triggered tasks data.
    """
    tasks_data = {}
    system_utils = SystemUtils()
    
    try:
        # Get systemd timers if available
        systemd_timers_result = system_utils.run_command(["systemctl", "list-timers", "--all"])
        if systemd_timers_result['success']:
            parsed_timers = parse_systemd_timers(systemd_timers_result['stdout'])
            tasks_data = parsed_timers
        else:
            tasks_data = []
        
    except Exception as e:
        tasks_data = []
    
    return tasks_data