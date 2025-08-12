"""Infrastructure security module for SEA.

This module provides security-related functionality including access control,
data protection, and secure operations for the application.

Modules:
    (To be implemented as needed)
"""

__version__ = "1.0.0"
__author__ = "Ahmad Rasheed"

from .hash_utils import HashUtils
from .integrity_checker import IntegrityChecker

__all__ = [
    'HashUtils',
    'IntegrityChecker'
]