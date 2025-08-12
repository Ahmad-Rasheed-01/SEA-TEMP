#!/usr/bin/env python3
"""
Directory Output Manager

A new output manager that saves each data section and subsection as separate JSON files
within a structured directory hierarchy, replacing the single compressed JSON approach.

Author: Ahmad Rasheed
"""

import os
import json
import datetime
import socket
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, List
from infrastructure.logging import get_logger


class DirectoryOutputManager:
    """
    Manages directory-based output where each data section and subsection
    is saved as a separate JSON file within a structured directory hierarchy.
    """
    
    def __init__(self, output_directory: str, collection_prefix: str = "sea_collection"):
        """
        Initialize the directory output manager.
        
        Args:
            output_directory: Base directory where the collection will be saved
            collection_prefix: Prefix for the collection directory name
        """
        self.base_output_directory = output_directory
        self.collection_prefix = collection_prefix
        self.logger = get_logger()
        
        # Collection directory will be created during initialization
        self.collection_directory = None
        self.is_initialized = False
        
        # Content tracking
        self.metadata = {}
        self.data_sections = {}
        
        # File tracking
        self.created_files = []
        self.created_directories = []
    
    def initialize(self, base_metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Initialize the collection directory structure.
        
        Args:
            base_metadata: Optional base metadata (ignored to keep only data)
            
        Returns:
            str: Path to the collection directory
        """
        if self.is_initialized:
            raise RuntimeError("Directory output manager already initialized")
        
        # Generate timestamp and hostname for directory naming only
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        hostname = socket.gethostname()
        
        # Create collection directory path
        collection_name = f"{self.collection_prefix}_{hostname}_{timestamp}"
        self.collection_directory = os.path.join(self.base_output_directory, collection_name)
        
        # Create the collection directory
        os.makedirs(self.collection_directory, exist_ok=True)
        self.created_directories.append(self.collection_directory)
        
        # Store metadata for saving
        self.metadata = base_metadata if base_metadata else {}
        
        self.is_initialized = True
        
        self.logger.info(f"Directory output manager initialized: {self.collection_directory}")
        return self.collection_directory
    
    def add_data_section(self, section_name: str, section_data: Any) -> None:
        """
        Add a data section, saving each subsection as separate JSON files in the root collection directory.
        
        Args:
            section_name: Name of the data section (e.g., 'users', 'logins')
            section_data: Data for the section (dict with subsections)
        """
        if not self.is_initialized:
            raise RuntimeError("Directory output manager not initialized")
        
        self.data_sections[section_name] = section_data
        
        # Save files directly in the collection directory (no subdirectories)
        # If section_data is a dictionary, save each key as a separate file
        if isinstance(section_data, dict):
            for subsection_name, subsection_data in section_data.items():
                self._save_subsection_file(self.collection_directory, subsection_name, subsection_data, section_name)
        else:
            # If section_data is not a dict, save it as a single file
            self._save_subsection_file(self.collection_directory, f"{section_name}_data", section_data, section_name)
        
        self.logger.debug(f"Data section '{section_name}' added to flat directory structure")
    
    def append_data_section(self, section_name: str, section_data: Any) -> None:
        """
        Append data to an existing section or create a new one if it doesn't exist.
        
        Args:
            section_name: Name of the data section
            section_data: Data to append to the section
        """
        if not self.is_initialized:
            raise RuntimeError("Directory output manager not initialized")
        
        if section_name in self.data_sections:
            # If section exists, merge the data
            if isinstance(self.data_sections[section_name], dict) and isinstance(section_data, dict):
                # Merge dictionaries
                for key, value in section_data.items():
                    if key in self.data_sections[section_name]:
                        # If key exists, append to list or convert to list
                        existing_value = self.data_sections[section_name][key]
                        if isinstance(existing_value, list):
                            if isinstance(value, list):
                                existing_value.extend(value)
                            else:
                                existing_value.append(value)
                        else:
                            # Convert to list and append
                            self.data_sections[section_name][key] = [existing_value, value]
                    else:
                        # New key, add directly
                        self.data_sections[section_name][key] = value
            else:
                # Convert to list and append
                if isinstance(self.data_sections[section_name], list):
                    if isinstance(section_data, list):
                        self.data_sections[section_name].extend(section_data)
                    else:
                        self.data_sections[section_name].append(section_data)
                else:
                    existing_data = self.data_sections[section_name]
                    self.data_sections[section_name] = [existing_data]
                    if isinstance(section_data, list):
                        self.data_sections[section_name].extend(section_data)
                    else:
                        self.data_sections[section_name].append(section_data)
        else:
            # If section doesn't exist, create it
            self.data_sections[section_name] = section_data
        
        # Re-save the updated section
        self.add_data_section(section_name, self.data_sections[section_name])
        
        self.logger.debug(f"Data appended to section '{section_name}'")
    
    def _save_subsection_file(self, output_dir: str, subsection_name: str, subsection_data: Any, section_name: str = None) -> None:
        """
        Save a subsection as a separate JSON file in the root collection directory.
        
        Args:
            output_dir: Directory where the file will be saved (collection root)
            subsection_name: Name of the subsection
            subsection_data: Data for the subsection
            section_name: Name of the parent section (for metadata)
        """
        try:
            # Save only the data content without metadata wrapper
            # Save to JSON file directly in the collection directory
            file_path = os.path.join(output_dir, f"{subsection_name}.json")
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(subsection_data, f, indent=2, ensure_ascii=False)
            
            self.created_files.append(file_path)
            self.logger.debug(f"Saved subsection file: {file_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to save subsection file {subsection_name}: {e}")
    
    # Metadata saving removed to keep only actual data
    
    def finalize(self) -> str:
        """
        Finalize the collection by creating a minimal summary file.
        
        Returns:
            str: Path to the collection directory
        """
        if not self.is_initialized:
            raise RuntimeError("Directory output manager not initialized")
        
        try:
            # Save metadata file if metadata exists
            if self.metadata:
                metadata_path = os.path.join(self.collection_directory, "collection_metadata.json")
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(self.metadata, f, indent=2, ensure_ascii=False)
                self.created_files.append(metadata_path)
            
            # Create collection summary with essential information
            summary = {
                "collection_info": {
                    "timestamp": self.metadata.get("timestamp", "unknown"),
                    "hostname": self.metadata.get("hostname", "unknown"),
                    "collection_directory": os.path.basename(self.collection_directory)
                },
                "statistics": {
                    "total_sections": len(self.data_sections),
                    "total_files": len(self.created_files) + 1,  # +1 for this summary file
                    "total_directories": len(self.created_directories)
                },
                "sections": list(self.data_sections.keys()),
                "created_files": [os.path.relpath(f, self.collection_directory) for f in self.created_files],
                "created_directories": [os.path.relpath(d, self.collection_directory) for d in self.created_directories if d != self.collection_directory]
            }
            
            # Save summary file
            summary_path = os.path.join(self.collection_directory, "collection_summary.json")
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            
            self.created_files.append(summary_path)
            
            self.logger.info(f"Collection finalized: {self.collection_directory}")
            self.logger.info(f"Total files created: {len(self.created_files)}")
            self.logger.info(f"Total directories created: {len(self.created_directories)}")
            
            return self.collection_directory
            
        except Exception as e:
            self.logger.error(f"Failed to finalize collection: {e}")
            raise
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get a summary of the current state.
        
        Returns:
            dict: Summary information
        """
        return {
            "initialized": self.is_initialized,
            "collection_directory": self.collection_directory,
            "output_format": "directory_structure",
            "data_sections_count": len(self.data_sections),
            "data_sections": list(self.data_sections.keys()),
            "files_created": len(self.created_files),
            "directories_created": len(self.created_directories)
        }
    
    def cleanup(self) -> None:
        """
        Clean up any temporary resources (not needed for directory structure).
        """
        # No temporary files to clean up in directory structure
        pass
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.cleanup()