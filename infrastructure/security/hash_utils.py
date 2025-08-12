"""Hash utilities for SEA security infrastructure."""

import hashlib
import os
from typing import Optional, Dict, Any
from infrastructure.logging import get_logger


class HashUtils:
    """Utilities for generating and verifying file hashes."""
    
    def __init__(self):
        """Initialize hash utilities."""
        self.logger = get_logger()
    
    @staticmethod
    def calculate_file_hash(file_path: str, algorithm: str = 'sha256') -> Optional[str]:
        """
        Calculate hash of a file.
        
        Args:
            file_path: Path to the file
            algorithm: Hash algorithm ('md5', 'sha1', 'sha256', 'sha512')
            
        Returns:
            str: Hexadecimal hash string, None if failed
        """
        try:
            # Get the hash object
            hash_obj = hashlib.new(algorithm)
            
            # Read file in chunks to handle large files
            with open(file_path, 'rb') as f:
                while chunk := f.read(8192):
                    hash_obj.update(chunk)
            
            return hash_obj.hexdigest()
        except Exception as e:
            logger = get_logger()
            logger.error(f"Failed to calculate {algorithm} hash for {file_path}: {e}")
            return None
    
    @staticmethod
    def calculate_string_hash(data: str, algorithm: str = 'sha256') -> Optional[str]:
        """
        Calculate hash of a string.
        
        Args:
            data: String data to hash
            algorithm: Hash algorithm ('md5', 'sha1', 'sha256', 'sha512')
            
        Returns:
            str: Hexadecimal hash string, None if failed
        """
        try:
            hash_obj = hashlib.new(algorithm)
            hash_obj.update(data.encode('utf-8'))
            return hash_obj.hexdigest()
        except Exception as e:
            logger = get_logger()
            logger.error(f"Failed to calculate {algorithm} hash for string: {e}")
            return None
    
    @staticmethod
    def calculate_multiple_hashes(file_path: str, algorithms: list = None) -> Dict[str, str]:
        """
        Calculate multiple hashes for a file.
        
        Args:
            file_path: Path to the file
            algorithms: List of algorithms to use (default: ['md5', 'sha1', 'sha256'])
            
        Returns:
            Dict[str, str]: Dictionary mapping algorithm names to hash values
        """
        if algorithms is None:
            algorithms = ['md5', 'sha1', 'sha256']
        
        hashes = {}
        logger = get_logger()
        
        try:
            # Initialize hash objects
            hash_objects = {}
            for algorithm in algorithms:
                try:
                    hash_objects[algorithm] = hashlib.new(algorithm)
                except ValueError:
                    logger.warning(f"Unsupported hash algorithm: {algorithm}")
                    continue
            
            # Read file once and update all hash objects
            with open(file_path, 'rb') as f:
                while chunk := f.read(8192):
                    for hash_obj in hash_objects.values():
                        hash_obj.update(chunk)
            
            # Get final hash values
            for algorithm, hash_obj in hash_objects.items():
                hashes[algorithm] = hash_obj.hexdigest()
            
        except Exception as e:
            logger.error(f"Failed to calculate hashes for {file_path}: {e}")
        
        return hashes
    
    @staticmethod
    def verify_file_hash(file_path: str, expected_hash: str, algorithm: str = 'sha256') -> bool:
        """
        Verify a file's hash against an expected value.
        
        Args:
            file_path: Path to the file
            expected_hash: Expected hash value
            algorithm: Hash algorithm used
            
        Returns:
            bool: True if hash matches, False otherwise
        """
        calculated_hash = HashUtils.calculate_file_hash(file_path, algorithm)
        if calculated_hash is None:
            return False
        
        return calculated_hash.lower() == expected_hash.lower()
    
    @staticmethod
    def get_file_integrity_info(file_path: str) -> Dict[str, Any]:
        """
        Get comprehensive integrity information for a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dict[str, Any]: Dictionary containing file integrity information
        """
        info = {
            'file_path': file_path,
            'exists': os.path.exists(file_path),
            'size': None,
            'hashes': {},
            'error': None
        }
        
        try:
            if info['exists']:
                info['size'] = os.path.getsize(file_path)
                info['hashes'] = HashUtils.calculate_multiple_hashes(file_path)
        except Exception as e:
            info['error'] = str(e)
        
        return info
    
    @staticmethod
    def generate_checksum_file(file_path: str, output_path: str = None, algorithm: str = 'sha256') -> Optional[str]:
        """
        Generate a checksum file for a given file.
        
        Args:
            file_path: Path to the file to checksum
            output_path: Path for the checksum file (auto-generated if None)
            algorithm: Hash algorithm to use
            
        Returns:
            str: Path to the generated checksum file, None if failed
        """
        try:
            # Calculate hash
            file_hash = HashUtils.calculate_file_hash(file_path, algorithm)
            if file_hash is None:
                return None
            
            # Generate output path if not provided
            if output_path is None:
                output_path = f"{file_path}.{algorithm}"
            
            # Write checksum file
            filename = os.path.basename(file_path)
            with open(output_path, 'w') as f:
                f.write(f"{file_hash}  {filename}\n")
            
            logger = get_logger()
            logger.info(f"Checksum file generated: {output_path}")
            return output_path
            
        except Exception as e:
            logger = get_logger()
            logger.error(f"Failed to generate checksum file: {e}")
            return None