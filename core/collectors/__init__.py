"""Core collectors package for SEA.

This package provides all data collection functionality organized by category.
Includes filesystem, network, system, and user data collectors.
"""

# Import filesystem collector functions
from .filesystem import (
    collect_triggered_tasks,
    collect_processes,
    collect_process_hunting,
    collect_file_system,


    collect_audit_logs,
    collect_all_login_logs
)

# Import network collector functions
from .network import (
    collect_network_shares,
    collect_network_ports,
    collect_established_connections,
    collect_network_caches
)

# Import system collector functions
from .system import (
    collect_os_settings,
    collect_services,
    collect_installed_software,

    collect_system_info,
    collect_applied_patches
)

# Import user data collector functions
from .user_data import (
    collect_users,
    collect_logins,
    collect_jobs,
    collect_data_accessed,
    collect_firefox_artifacts
)

__all__ = [
    # Memory collector class
    'MemoryCollector',
    
    # Filesystem collectors
    'collect_triggered_tasks',
    'collect_processes',
    'collect_process_hunting',
    'collect_file_system',


    'collect_audit_logs',
    'collect_all_login_logs',
    
    # Network collectors
    'collect_network_shares',
    'collect_network_ports',
    'collect_established_connections',
    'collect_network_caches',
    
    # System collectors
    'collect_os_settings',
    'collect_services',
    'collect_installed_software',

    'collect_system_info',
    'collect_applied_patches',
    
    # User data collectors
    'collect_users',
    'collect_logins',
    'collect_jobs',
    'collect_data_accessed',
    'collect_firefox_artifacts'
]