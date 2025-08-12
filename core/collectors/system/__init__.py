"""System data collection package.

This package provides functions for collecting various system-related data including
OS settings, services, installed software, network configuration, and system information.
"""

from .os_settings import collect_os_settings
from .services import collect_services
from .software import collect_installed_software
from .patches import collect_applied_patches
from .system_info import collect_system_info

__all__ = [
    'collect_os_settings',
    'collect_services',
    'collect_installed_software',
    'collect_applied_patches',
    'collect_system_info'
]