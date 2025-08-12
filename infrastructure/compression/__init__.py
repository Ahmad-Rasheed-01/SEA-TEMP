"""Infrastructure compression module for SEA.

This module provides compression and archiving functionality for collected data.

Modules:
    compressor: Data compression and archiving utilities
"""

__version__ = "1.0.0"
__author__ = "Ahmad Rasheed"

from .compressor import StreamingJSONCompressor, get_compressed_file_size, verify_compressed_json

__all__ = ['StreamingJSONCompressor', 'get_compressed_file_size', 'verify_compressed_json']