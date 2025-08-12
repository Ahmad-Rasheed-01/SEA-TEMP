"""Input validation utilities for the SEA application."""

from .validation.common import (
    ValidationError, CommonValidator, PathValidator as BasePathValidator,
    StringValidator as BaseStringValidator, CollectionValidator as BaseCollectionValidator,
    Validator as BaseValidator, validate_output_path as base_validate_output_path,
    validate_collection_config as base_validate_collection_config
)
from pathlib import Path
from typing import Dict, Any, List, Optional, Union


class PathValidator(BasePathValidator):
    """Validator for file and directory paths with enhanced error handling."""
    
    @staticmethod
    def validate_output_path(path: Union[str, Path]) -> Path:
        """Validate output directory path with field-specific error handling.
        
        Args:
            path: Path to validate
            
        Returns:
            Path: Validated Path object
            
        Raises:
            ValidationError: If path is invalid
        """
        try:
            CommonValidator.validate_output_path(path)
            return Path(path).resolve()
        except ValidationError as e:
            # Re-raise with field information for GUI compatibility
            raise ValidationError(str(e), "output_path")
    
    @staticmethod
    def validate_file_path(path: Union[str, Path], must_exist: bool = True) -> Path:
        """Validate file path with field-specific error handling.
        
        Args:
            path: File path to validate
            must_exist: Whether file must exist
            
        Returns:
            Path: Validated Path object
            
        Raises:
            ValidationError: If path is invalid
        """
        try:
            CommonValidator.validate_path(path, must_exist=must_exist, must_be_file=True)
            return Path(path).resolve()
        except ValidationError as e:
            # Re-raise with field information for GUI compatibility
            raise ValidationError(str(e), "file_path")


class CollectionValidator(BaseCollectionValidator):
    """Validator for collection configuration with enhanced error handling."""
    
    @staticmethod
    def validate_collection_options(options: Dict[str, Any]) -> None:
        """Validate collection options with field-specific error handling.
        
        Args:
            options: Collection options dictionary
            
        Raises:
            ValidationError: If options are invalid
        """
        if not isinstance(options, dict):
            raise ValidationError(
                "Collection options must be a dictionary",
                "collection_options"
            )
        
        if not options:
            raise ValidationError(
                "Collection options cannot be empty",
                "collection_options"
            )
        
        # Check if at least one option is enabled
        if not any(value for value in options.values() if isinstance(value, bool)):
            raise ValidationError(
                "At least one collection option must be enabled",
                "collection_options"
            )
    



class StringValidator(BaseStringValidator):
    """Validator for string inputs with enhanced error handling."""
    
    @staticmethod
    def validate_non_empty_string(value: str, field_name: str) -> str:
        """Validate that string is not empty with field-specific error handling.
        
        Args:
            value: String to validate
            field_name: Name of the field for error messages
            
        Returns:
            str: Validated string
            
        Raises:
            ValidationError: If string is empty or invalid
        """
        try:
            CommonValidator.validate_string(value, min_length=1, allow_empty=False)
            return value.strip()
        except ValidationError as e:
            # Re-raise with field information for GUI compatibility
            raise ValidationError(f"{field_name}: {str(e)}", field_name)
    
    @staticmethod
    def validate_filename(filename: str) -> str:
        """Validate filename for illegal characters with enhanced validation.
        
        Args:
            filename: Filename to validate
            
        Returns:
            str: Validated filename
            
        Raises:
            ValidationError: If filename contains illegal characters
        """
        try:
            # Use centralized string validation first
            CommonValidator.validate_string(filename, min_length=1, allow_empty=False)
            filename = filename.strip()
            
            # Additional filename-specific validation
            import re
            
            # Check for illegal characters (Windows and Unix)
            illegal_chars = r'[<>:"/\\|?*]'
            if re.search(illegal_chars, filename):
                raise ValidationError(
                    "Filename contains illegal characters: < > : \" / \\ | ? *",
                    "filename"
                )
            
            # Check for reserved names (Windows)
            reserved_names = {
                'CON', 'PRN', 'AUX', 'NUL',
                'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
                'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
            }
            
            name_without_ext = filename.split('.')[0].upper()
            if name_without_ext in reserved_names:
                raise ValidationError(
                    f"Filename '{filename}' uses a reserved name",
                    "filename"
                )
            
            return filename
        except ValidationError as e:
            # Re-raise with field information if not already set
            if not hasattr(e, 'field') or not e.field:
                raise ValidationError(str(e), "filename")
            raise


class Validator:
    """Main validator class that combines all validation utilities."""
    
    path = PathValidator
    collection = CollectionValidator
    string = StringValidator
    
    @staticmethod
    def validate_all(validations: List[tuple]) -> None:
        """Run multiple validations and collect all errors.
        
        Args:
            validations: List of (validator_func, *args) tuples
            
        Raises:
            ValidationError: If any validation fails
        """
        errors = []
        
        for validation in validations:
            validator_func = validation[0]
            args = validation[1:]
            
            try:
                validator_func(*args)
            except ValidationError as e:
                errors.append(e)
        
        if errors:
            # Combine all error messages
            messages = [str(error) for error in errors]
            combined_message = "Multiple validation errors:\n" + "\n".join(f"- {msg}" for msg in messages)
            raise ValidationError(combined_message)


# Convenience functions for common validations
def validate_output_path(path: Union[str, Path]) -> Path:
    """Convenience function to validate output path."""
    return Validator.path.validate_output_path(path)


def validate_collection_config(output_path: str, options: Dict[str, Any]) -> None:
    """Validate complete collection configuration.
    
    Args:
        output_path: Output directory path
        options: Collection options
        
    Raises:
        ValidationError: If any part of configuration is invalid
    """
    validations = [
        (Validator.path.validate_output_path, output_path),
        (Validator.collection.validate_collection_options, options)
    ]
    
    Validator.validate_all(validations)