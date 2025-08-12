"""Core orchestration module for SEA.

This module provides orchestration and coordination services for data collection
operations, managing the flow and coordination between different collectors.

Modules:
    collection_manager: Unified collection management and orchestration
"""

__version__ = "1.0.0"
__author__ = "Ahmad Rasheed"

from .collection_manager import UnifiedCollectionManager
from .collection_manager import UnifiedCollectionManager as CollectionManager

__all__ = ['UnifiedCollectionManager', 'CollectionManager']