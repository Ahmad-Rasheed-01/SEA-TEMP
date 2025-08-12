"""Browser artifacts collection package.

This package provides comprehensive browser data collection capabilities
for various browsers including Firefox, Chrome, and others.
"""

from .browser_utils import find_browser_profiles, convert_timestamp
from .firefox.firefox_collector import collect_firefox_artifacts

__all__ = [
    'collect_firefox_artifacts',
    'find_browser_profiles', 
    'convert_timestamp'
]