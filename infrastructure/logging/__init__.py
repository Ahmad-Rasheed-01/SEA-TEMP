"""Infrastructure logging module for SEA.

This module provides centralized logging functionality for the entire application.

Modules:
    logger: Core logging functionality and configuration
"""

__version__ = "1.0.0"
__author__ = "Ahmad Rasheed"

from .logger import get_logger, initialize_logging, log_application_exit, cleanup_logging

__all__ = ['get_logger', 'initialize_logging', 'log_application_exit', 'cleanup_logging']