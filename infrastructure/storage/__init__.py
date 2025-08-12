"""Storage infrastructure for SEA.

Provides file management, path utilities, and storage operations.
"""

from .file_manager import FileManager
from .path_utils import PathUtils

__all__ = [
    'FileManager',
    'PathUtils'
]

__version__ = "1.0.0"
__author__ = "SEA Development Team"