"""Common validation utilities for the application.

This module centralizes validation functions that are used across multiple
components to reduce code duplication and ensure consistency.
"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class ValidationError(Exception):
    """Custom exception for validation errors."""
    def __init__(self, message: str, field: str = None):
        super().__init__(message)
        self.message = message
        self.field = field


class CommonValidator:
    """Common validation utilities used across the application."""
    
    @staticmethod
    def validate_path(path: Union[str, Path], must_exist: bool = True, 
                     must_be_file: bool = False, must_be_dir: bool = False) -> bool:
        """Validate a file or directory path.
        
        Args:
            path: Path to validate
            must_exist: Whether the path must exist
            must_be_file: Whether the path must be a file
            must_be_dir: Whether the path must be a directory
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if not path:
            raise ValidationError("Path cannot be empty")
        
        path_obj = Path(path)
        
        if must_exist and not path_obj.exists():
            raise ValidationError(f"Path does not exist: {path}")
        
        if must_be_file and path_obj.exists() and not path_obj.is_file():
            raise ValidationError(f"Path is not a file: {path}")
        
        if must_be_dir and path_obj.exists() and not path_obj.is_dir():
            raise ValidationError(f"Path is not a directory: {path}")
        
        return True
    
    @staticmethod
    def validate_output_path(path: Union[str, Path], create_parent: bool = True) -> bool:
        """Validate an output path, optionally creating parent directories.
        
        Args:
            path: Output path to validate
            create_parent: Whether to create parent directories
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if not path:
            raise ValidationError("Output path cannot be empty")
        
        path_obj = Path(path)
        parent_dir = path_obj.parent
        
        if not parent_dir.exists():
            if create_parent:
                try:
                    parent_dir.mkdir(parents=True, exist_ok=True)
                except OSError as e:
                    raise ValidationError(f"Cannot create parent directory: {e}")
            else:
                raise ValidationError(f"Parent directory does not exist: {parent_dir}")
        
        # Check if we can write to the parent directory
        if not os.access(parent_dir, os.W_OK):
            raise ValidationError(f"No write permission for directory: {parent_dir}")
        
        return True
    
    @staticmethod
    def validate_string(value: Any, min_length: int = 0, max_length: Optional[int] = None,
                       pattern: Optional[str] = None, allow_empty: bool = True) -> bool:
        """Validate a string value.
        
        Args:
            value: Value to validate
            min_length: Minimum string length
            max_length: Maximum string length
            pattern: Regex pattern to match
            allow_empty: Whether empty strings are allowed
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if value is None:
            if allow_empty:
                return True
            else:
                raise ValidationError("Value cannot be None")
        
        if not isinstance(value, str):
            raise ValidationError(f"Value must be a string, got {type(value).__name__}")
        
        if not allow_empty and len(value) == 0:
            raise ValidationError("Value cannot be empty")
        
        if len(value) < min_length:
            raise ValidationError(f"Value must be at least {min_length} characters long")
        
        if max_length is not None and len(value) > max_length:
            raise ValidationError(f"Value must be at most {max_length} characters long")
        
        if pattern is not None and not re.match(pattern, value):
            raise ValidationError(f"Value does not match required pattern: {pattern}")
        
        return True
    
    @staticmethod
    def validate_integer(value: Any, min_value: Optional[int] = None, 
                        max_value: Optional[int] = None) -> bool:
        """Validate an integer value.
        
        Args:
            value: Value to validate
            min_value: Minimum allowed value
            max_value: Maximum allowed value
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(value, int):
            try:
                value = int(value)
            except (ValueError, TypeError):
                raise ValidationError(f"Value must be an integer, got {type(value).__name__}")
        
        if min_value is not None and value < min_value:
            raise ValidationError(f"Value must be at least {min_value}")
        
        if max_value is not None and value > max_value:
            raise ValidationError(f"Value must be at most {max_value}")
        
        return True
    
    @staticmethod
    def validate_memory_size(value: Union[str, int], unit: str = 'MB') -> bool:
        """Validate memory size values.
        
        Args:
            value: Memory size value
            unit: Memory unit (B, KB, MB, GB)
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if isinstance(value, str):
            # Try to extract number and unit from string
            match = re.match(r'^(\d+)\s*([KMGT]?B)?$', value.upper())
            if not match:
                raise ValidationError(f"Invalid memory size format: {value}")
            
            size_value = int(match.group(1))
            size_unit = match.group(2) or unit
        else:
            size_value = value
            size_unit = unit
        
        # Validate the numeric value
        CommonValidator.validate_integer(size_value, min_value=1)
        
        # Validate the unit
        valid_units = ['B', 'KB', 'MB', 'GB', 'TB']
        if size_unit not in valid_units:
            raise ValidationError(f"Invalid memory unit: {size_unit}. Must be one of {valid_units}")
        
        return True
    
    @staticmethod
    def validate_collection_config(config: Dict[str, Any]) -> bool:
        """Validate collection configuration.
        
        Args:
            config: Configuration dictionary to validate
            
        Returns:
            bool: True if valid
            
        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(config, dict):
            raise ValidationError("Configuration must be a dictionary")
        
        # Validate required fields
        required_fields = ['output_path', 'collection_type']
        for field in required_fields:
            if field not in config:
                raise ValidationError(f"Missing required field: {field}")
        
        # Validate output path
        CommonValidator.validate_output_path(config['output_path'])
        
        # Validate collection type
        valid_types = ['memory', 'disk', 'network', 'system', 'full']
        if config['collection_type'] not in valid_types:
            raise ValidationError(f"Invalid collection type: {config['collection_type']}")
        
        # Validate optional fields
        if 'memory_limit' in config:
            CommonValidator.validate_memory_size(config['memory_limit'])
        
        if 'timeout' in config:
            CommonValidator.validate_integer(config['timeout'], min_value=1)
        
        return True
    

    
    @staticmethod
    def validate_all(validators: List[callable]) -> bool:
        """Run multiple validators and collect all errors.
        
        Args:
            validators: List of validator functions to run
            
        Returns:
            bool: True if all validators pass
            
        Raises:
            ValidationError: If any validator fails (with combined error messages)
        """
        errors = []
        
        for validator in validators:
            try:
                validator()
            except ValidationError as e:
                errors.append(str(e))
            except Exception as e:
                errors.append(f"Unexpected validation error: {e}")
        
        if errors:
            raise ValidationError("\n".join(errors))
        
        return True


# Convenience functions for backward compatibility
def validate_output_path(path: Union[str, Path]) -> bool:
    """Convenience function for output path validation."""
    return CommonValidator.validate_output_path(path)


def validate_collection_config(config: Dict[str, Any]) -> bool:
    """Convenience function for collection config validation."""
    return CommonValidator.validate_collection_config(config)





# Base validator classes for inheritance
class BasePathValidator:
    """Base class for path validators."""
    pass


class BaseCollectionValidator:
    """Base class for collection validators."""
    pass


class BaseStringValidator:
    """Base class for string validators."""
    pass


# Legacy compatibility classes
class PathValidator:
    """Legacy path validator for backward compatibility."""
    
    @staticmethod
    def validate(path: Union[str, Path], **kwargs) -> bool:
        return CommonValidator.validate_path(path, **kwargs)


class StringValidator:
    """Legacy string validator for backward compatibility."""
    
    @staticmethod
    def validate(value: Any, **kwargs) -> bool:
        return CommonValidator.validate_string(value, **kwargs)


class Validator:
    """Legacy validator class for backward compatibility."""
    
    @staticmethod
    def validate_all(validators: List[callable]) -> bool:
        return CommonValidator.validate_all(validators)


class CollectionValidator:
    """Legacy collection validator for backward compatibility."""
    
    @staticmethod
    def validate(config: Dict[str, Any]) -> bool:
        return CommonValidator.validate_collection_config(config)