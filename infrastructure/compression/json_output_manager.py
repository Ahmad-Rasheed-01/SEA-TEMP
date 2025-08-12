#!/usr/bin/env python3
"""
JSON Output Manager

A common utility for managing .json.gz output files that handles all collection scenarios:
- Artifact collection
- System information collection

Author: Ahmad Rasheed
"""

import os
import json
import gzip
import tempfile
import datetime
import socket
import shutil
from typing import Dict, Any, Optional, List
from infrastructure.logging import get_logger


class JSONOutputManager:
    """
    Manages JSON.gz output files for all collection scenarios.
    Provides a unified interface for initializing, writing, and finalizing output files.
    """
    
    def __init__(self, output_directory: str, filename_prefix: str = "sea_output"):
        """
        Initialize the JSON output manager.
        
        Args:
            output_directory: Directory where the output file will be saved
            filename_prefix: Prefix for the output filename
        """
        self.output_directory = output_directory
        self.filename_prefix = filename_prefix
        self.logger = get_logger()
        
        # File handling
        self.temp_file = None
        self.gz_file = None
        self.final_path = None
        self.is_initialized = False
        
        # Content tracking
        self.metadata = {}
        self.data_sections = {}
        
        # State tracking
        self.sections_written = []
    
    def initialize(self, base_metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Initialize the output file with base metadata.
        
        Args:
            base_metadata: Optional base metadata to include
            
        Returns:
            str: Path to the final output file
        """
        if self.is_initialized:
            raise RuntimeError("Output manager already initialized")
        
        # Generate timestamp and hostname
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        hostname = socket.gethostname()
        
        # Create final output path
        self.final_path = os.path.join(
            self.output_directory,
            f"{self.filename_prefix}_{hostname}_{timestamp}.json.gz"
        )
        
        # Preserve existing metadata
        existing_metadata = self.metadata.copy()
        
        # Set up base metadata
        self.metadata = {
            "timestamp": timestamp,
            "hostname": hostname,
            "version": "1.0.0"  # Default version
        }
        
        # Add any additional base metadata
        if base_metadata:
            self.metadata.update(base_metadata)
        
        # Restore any existing metadata
        self.metadata.update(existing_metadata)
        
        self.is_initialized = True
        
        # Create the initial JSON file immediately
        self._write_current_state()
        
        self.logger.info(f"JSON output manager initialized: {self.final_path}")
        
        return self.final_path
    

    

    

        
        # Update file immediately
        self._write_current_state()
        
        self.logger.debug("Data added")
    
    def add_data_section(self, section_name: str, section_data: Any) -> None:
        """
        Add a data section.
        
        Args:
            section_name: Name of the data section
            section_data: Data for the section
        """
        if not self.is_initialized:
            raise RuntimeError("Output manager not initialized")
        
        self.data_sections[section_name] = section_data
        
        # Update file immediately
        self._write_current_state()
        
        self.logger.debug(f"Data section '{section_name}' added")
    
    def append_data_section(self, section_name: str, section_data: Any) -> None:
        """
        Append data to an existing section or create a new one if it doesn't exist.
        
        Args:
            section_name: Name of the data section
            section_data: Data to append to the section
        """
        if not self.is_initialized:
            raise RuntimeError("Output manager not initialized")
        
        if section_name in self.data_sections:
            # If section exists and is a list, append to it
            if isinstance(self.data_sections[section_name], list):
                if isinstance(section_data, list):
                    self.data_sections[section_name].extend(section_data)
                else:
                    self.data_sections[section_name].append(section_data)
            else:
                # If section exists but is not a list, convert to list and append
                existing_data = self.data_sections[section_name]
                self.data_sections[section_name] = [existing_data]
                if isinstance(section_data, list):
                    self.data_sections[section_name].extend(section_data)
                else:
                    self.data_sections[section_name].append(section_data)
        else:
            # If section doesn't exist, create it
            self.data_sections[section_name] = section_data
        
        # Update file immediately
        self._write_current_state()
        
        self.logger.debug(f"Data appended to section '{section_name}'")
    
    def _write_current_state(self) -> None:
        """
        Write the current state to the JSON file immediately.
        This ensures data is preserved even if collection is interrupted.
        """
        if not self.final_path:
            return
        
        temp_path = None
        try:
            # Create the complete JSON structure
            output_data = {
                "metadata": self.metadata
            }
            
            # Add data sections
            output_data["data"] = {}
            
            # Add data sections
            for section_name, section_data in self.data_sections.items():
                output_data["data"][section_name] = section_data
            
            # Write to compressed file atomically
            temp_path = self.final_path + ".tmp"
            with gzip.open(temp_path, 'wt', encoding='utf-8') as f:
                json.dump(output_data, f, indent=4)
            
            # Atomic move to final location
            import shutil
            shutil.move(temp_path, self.final_path)
            
            self.logger.debug(f"JSON state written to: {self.final_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to write current state: {e}")
            # Clean up temporary file if it exists
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                    self.logger.debug(f"Cleaned up temporary file: {temp_path}")
                except Exception as cleanup_error:
                    self.logger.warning(f"Failed to clean up temporary file {temp_path}: {cleanup_error}")
            # Don't raise exception to avoid interrupting collection
    
    def finalize(self) -> str:
        """
        Finalize the JSON file (final write to ensure completeness).
        
        Returns:
            str: Path to the finalized file
        """
        if not self.is_initialized:
            raise RuntimeError("Output manager not initialized")
        
        try:
            # Ensure final state is written
            self._write_current_state()
            
            self.logger.info(f"Output file finalized: {self.final_path}")
            return self.final_path
            
        except Exception as e:
            self.logger.error(f"Failed to finalize output file: {e}")
            raise
    
    def get_scenario_type(self) -> str:
        """
        Determine the collection scenario type.
        
        Returns:
            str: Scenario type ('artifacts_only' or 'empty')
        """
        has_artifacts = len(self.data_sections) > 0
        
        if has_artifacts:
            return "artifacts_only"
        else:
            return "empty"
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of the current state.
        
        Returns:
            dict: Summary information
        """
        return {
            "initialized": self.is_initialized,
            "final_path": self.final_path,
            "scenario_type": self.get_scenario_type(),
            "data_sections_count": len(self.data_sections),
            "data_sections": list(self.data_sections.keys())
        }
    
    def cleanup(self) -> None:
        """
        Clean up any temporary resources.
        """
        # Clean up any remaining temporary files
        if self.final_path:
            temp_path = self.final_path + ".tmp"
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                    self.logger.debug(f"Cleaned up remaining temporary file: {temp_path}")
                except Exception as e:
                    self.logger.warning(f"Failed to clean up temporary file {temp_path}: {e}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.cleanup()