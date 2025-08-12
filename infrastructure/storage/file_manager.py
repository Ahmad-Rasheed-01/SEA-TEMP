"""File management utilities for SEA infrastructure."""

import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any
from infrastructure.logging import get_logger


class FileManager:
    """Manages file operations for the SEA application."""
    
    def __init__(self):
        """Initialize the file manager."""
        self.logger = get_logger()
        self.temp_files: List[str] = []
        
    def create_directory(self, path: str, exist_ok: bool = True) -> bool:
        """
        Create a directory with proper error handling.
        
        Args:
            path: Directory path to create
            exist_ok: Whether to ignore if directory already exists
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            os.makedirs(path, exist_ok=exist_ok)
            self.logger.info(f"Directory created: {path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to create directory {path}: {e}")
            return False
    
    def copy_file(self, src: str, dst: str) -> bool:
        """
        Copy a file with error handling.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            shutil.copy2(src, dst)
            self.logger.info(f"File copied: {src} -> {dst}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to copy file {src} to {dst}: {e}")
            return False
    
    def move_file(self, src: str, dst: str) -> bool:
        """
        Move a file with error handling.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            shutil.move(src, dst)
            self.logger.info(f"File moved: {src} -> {dst}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to move file {src} to {dst}: {e}")
            return False
    
    def delete_file(self, path: str) -> bool:
        """
        Delete a file with error handling.
        
        Args:
            path: File path to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if os.path.exists(path):
                os.remove(path)
                self.logger.info(f"File deleted: {path}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete file {path}: {e}")
            return False
    
    def create_temp_file(self, suffix: str = None, prefix: str = None) -> Optional[str]:
        """
        Create a temporary file.
        
        Args:
            suffix: File suffix
            prefix: File prefix
            
        Returns:
            str: Path to temporary file, None if failed
        """
        try:
            fd, path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
            os.close(fd)
            self.temp_files.append(path)
            self.logger.debug(f"Temporary file created: {path}")
            return path
        except Exception as e:
            self.logger.error(f"Failed to create temporary file: {e}")
            return None
    
    def get_file_size(self, path: str) -> Optional[int]:
        """
        Get file size in bytes.
        
        Args:
            path: File path
            
        Returns:
            int: File size in bytes, None if failed
        """
        try:
            return os.path.getsize(path)
        except Exception as e:
            self.logger.error(f"Failed to get file size for {path}: {e}")
            return None
    
    def cleanup_temp_files(self) -> None:
        """
        Clean up all temporary files created by this manager.
        """
        for temp_file in self.temp_files:
            self.delete_file(temp_file)
        self.temp_files.clear()
        self.logger.info("Temporary files cleaned up")
    
    def __del__(self):
        """Cleanup on destruction."""
        self.cleanup_temp_files()