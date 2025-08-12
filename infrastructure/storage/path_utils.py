"""Path utilities for SEA infrastructure."""

import os
import platform
from pathlib import Path
from typing import Optional, List
from datetime import datetime
from infrastructure.logging import get_logger


class PathUtils:
    """Utilities for path operations and management."""
    
    def __init__(self):
        """Initialize path utilities."""
        self.logger = get_logger()
    
    @staticmethod
    def normalize_path(path: str) -> str:
        """
        Normalize a path for the current operating system.
        
        Args:
            path: Path to normalize
            
        Returns:
            str: Normalized path
        """
        return os.path.normpath(os.path.expanduser(path))
    
    @staticmethod
    def is_valid_path(path: str) -> bool:
        """
        Check if a path is valid for the current operating system.
        
        Args:
            path: Path to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            Path(path)
            return True
        except (OSError, ValueError):
            return False
    
    @staticmethod
    def ensure_directory_exists(path: str) -> bool:
        """
        Ensure a directory exists, creating it if necessary.
        
        Args:
            path: Directory path
            
        Returns:
            bool: True if directory exists or was created, False otherwise
        """
        try:
            os.makedirs(path, exist_ok=True)
            return True
        except Exception:
            return False
    
    @staticmethod
    def get_safe_filename(filename: str) -> str:
        """
        Convert a filename to a safe version for the current OS.
        
        Args:
            filename: Original filename
            
        Returns:
            str: Safe filename
        """
        # Characters that are invalid in filenames on Windows
        invalid_chars = '<>:"/\\|?*'
        
        safe_filename = filename
        for char in invalid_chars:
            safe_filename = safe_filename.replace(char, '_')
        
        # Remove leading/trailing spaces and dots
        safe_filename = safe_filename.strip(' .')
        
        # Ensure filename is not empty
        if not safe_filename:
            safe_filename = 'unnamed_file'
        
        return safe_filename
    
    @staticmethod
    def generate_timestamped_dirname(hostname: str = None) -> str:
        """
        Generate a timestamped directory name following SEA conventions.
        
        Args:
            hostname: System hostname (auto-detected if None)
            
        Returns:
            str: Timestamped directory name
        """
        if hostname is None:
            hostname = platform.node() or 'unknown'
        
        # Make hostname safe for filename
        safe_hostname = PathUtils.get_safe_filename(hostname)
        
        # Generate timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        return f"sea_output_{safe_hostname}_{timestamp}"
    
    @staticmethod
    def generate_timestamped_filename(base_name: str, extension: str = None) -> str:
        """
        Generate a timestamped filename.
        
        Args:
            base_name: Base name for the file
            extension: File extension (without dot)
            
        Returns:
            str: Timestamped filename
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_base = PathUtils.get_safe_filename(base_name)
        
        if extension:
            return f"{safe_base}_{timestamp}.{extension}"
        else:
            return f"{safe_base}_{timestamp}"
    
    @staticmethod
    def get_relative_path(path: str, base_path: str) -> Optional[str]:
        """
        Get relative path from base path.
        
        Args:
            path: Target path
            base_path: Base path
            
        Returns:
            str: Relative path, None if not possible
        """
        try:
            return os.path.relpath(path, base_path)
        except ValueError:
            return None
    
    @staticmethod
    def join_paths(*paths: str) -> str:
        """
        Join multiple paths safely.
        
        Args:
            *paths: Path components to join
            
        Returns:
            str: Joined path
        """
        return os.path.join(*paths)
    
    @staticmethod
    def get_file_extension(path: str) -> str:
        """
        Get file extension from path.
        
        Args:
            path: File path
            
        Returns:
            str: File extension (without dot)
        """
        return os.path.splitext(path)[1].lstrip('.')
    
    @staticmethod
    def get_filename_without_extension(path: str) -> str:
        """
        Get filename without extension.
        
        Args:
            path: File path
            
        Returns:
            str: Filename without extension
        """
        return os.path.splitext(os.path.basename(path))[0]
    
    @staticmethod
    def list_files_in_directory(directory: str, pattern: str = None) -> List[str]:
        """
        List files in a directory, optionally filtered by pattern.
        
        Args:
            directory: Directory to search
            pattern: File pattern (glob style)
            
        Returns:
            List[str]: List of file paths
        """
        try:
            if pattern:
                from glob import glob
                search_pattern = os.path.join(directory, pattern)
                return glob(search_pattern)
            else:
                files = []
                for item in os.listdir(directory):
                    item_path = os.path.join(directory, item)
                    if os.path.isfile(item_path):
                        files.append(item_path)
                return files
        except Exception:
            return []