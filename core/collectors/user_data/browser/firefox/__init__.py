"""Firefox browser data collection module.

This module provides functionality for collecting various Firefox artifacts
including browsing history, downloads, add-ons, and search history.
"""

from .firefox_collector import collect_firefox_artifacts
from .firefox_history import collect_browsing_history
from .firefox_downloads import collect_downloads
from .firefox_addons import collect_addons
from .firefox_search import collect_search_history

__all__ = [
    'collect_firefox_artifacts',
    'collect_browsing_history',
    'collect_downloads',
    'collect_addons',
    'collect_search_history'
]