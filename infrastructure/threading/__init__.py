"""Infrastructure threading module for SEA.

This module provides threading and concurrency management for data collection operations.

Modules:
    thread_manager: Thread management and collection coordination
"""

__version__ = "1.0.0"
__author__ = "Ahmad Rasheed"

from .thread_manager import CollectionThread

__all__ = ['CollectionThread']