"""User data collection package.

This package provides modular user data collection functionality,
organized by data type for better maintainability and clarity.
"""

from .users_main import collect_users
from .logins import collect_logins
from .jobs import collect_jobs
from .important_files_metadata import collect_data_accessed
from .browser import collect_firefox_artifacts

__all__ = [
    'collect_users',
    'collect_logins',
    'collect_jobs',
    'collect_data_accessed',
    'collect_firefox_artifacts'
]