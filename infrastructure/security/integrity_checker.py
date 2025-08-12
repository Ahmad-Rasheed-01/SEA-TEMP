"""Integrity checking utilities for SEA security infrastructure."""

import os
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
from .hash_utils import HashUtils
from infrastructure.logging import get_logger


class IntegrityChecker:
    """Manages integrity checking for collected evidence files."""
    
    def __init__(self):
        """Initialize integrity checker."""
        self.logger = get_logger()
        self.hash_utils = HashUtils()
    
    def create_integrity_manifest(self, directory: str, output_file: str = None) -> Optional[str]:
        """
        Create an integrity manifest for all files in a directory.
        
        Args:
            directory: Directory to scan
            output_file: Output manifest file path (auto-generated if None)
            
        Returns:
            str: Path to the manifest file, None if failed
        """
        try:
            if output_file is None:
                output_file = os.path.join(directory, 'integrity_manifest.json')
            
            manifest = {
                'created_at': datetime.now().isoformat(),
                'directory': directory,
                'files': {},
                'summary': {
                    'total_files': 0,
                    'total_size': 0
                }
            }
            
            # Scan directory for files
            for root, dirs, files in os.walk(directory):
                for file in files:
                    file_path = os.path.join(root, file)
                    
                    # Skip the manifest file itself
                    if file_path == output_file:
                        continue
                    
                    # Get relative path for the manifest
                    rel_path = os.path.relpath(file_path, directory)
                    
                    # Get file info
                    file_info = self.hash_utils.get_file_integrity_info(file_path)
                    
                    if file_info['exists'] and not file_info.get('error'):
                        manifest['files'][rel_path] = {
                            'size': file_info['size'],
                            'hashes': file_info['hashes'],
                            'modified_time': os.path.getmtime(file_path)
                        }
                        
                        manifest['summary']['total_files'] += 1
                        manifest['summary']['total_size'] += file_info['size']
            
            # Write manifest file
            with open(output_file, 'w') as f:
                json.dump(manifest, f, indent=2)
            
            self.logger.info(f"Integrity manifest created: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Failed to create integrity manifest: {e}")
            return None
    
    def verify_integrity_manifest(self, manifest_file: str) -> Dict[str, Any]:
        """
        Verify files against an integrity manifest.
        
        Args:
            manifest_file: Path to the integrity manifest
            
        Returns:
            Dict[str, Any]: Verification results
        """
        results = {
            'verified_at': datetime.now().isoformat(),
            'manifest_file': manifest_file,
            'status': 'failed',
            'files_checked': 0,
            'files_verified': 0,
            'files_failed': 0,
            'files_missing': 0,
            'details': {},
            'errors': []
        }
        
        try:
            # Load manifest
            with open(manifest_file, 'r') as f:
                manifest = json.load(f)
            
            base_directory = os.path.dirname(manifest_file)
            
            # Verify each file
            for rel_path, expected_info in manifest['files'].items():
                file_path = os.path.join(base_directory, rel_path)
                results['files_checked'] += 1
                
                file_result = {
                    'status': 'unknown',
                    'issues': []
                }
                
                # Check if file exists
                if not os.path.exists(file_path):
                    file_result['status'] = 'missing'
                    file_result['issues'].append('File not found')
                    results['files_missing'] += 1
                else:
                    # Check file size
                    current_size = os.path.getsize(file_path)
                    if current_size != expected_info['size']:
                        file_result['issues'].append(f"Size mismatch: expected {expected_info['size']}, got {current_size}")
                    
                    # Check hashes
                    current_hashes = self.hash_utils.calculate_multiple_hashes(
                        file_path, list(expected_info['hashes'].keys())
                    )
                    
                    hash_mismatches = []
                    for algorithm, expected_hash in expected_info['hashes'].items():
                        current_hash = current_hashes.get(algorithm)
                        if current_hash != expected_hash:
                            hash_mismatches.append(f"{algorithm}: expected {expected_hash}, got {current_hash}")
                    
                    if hash_mismatches:
                        file_result['issues'].extend(hash_mismatches)
                    
                    # Determine overall status
                    if file_result['issues']:
                        file_result['status'] = 'failed'
                        results['files_failed'] += 1
                    else:
                        file_result['status'] = 'verified'
                        results['files_verified'] += 1
                
                results['details'][rel_path] = file_result
            
            # Determine overall status
            if results['files_missing'] == 0 and results['files_failed'] == 0:
                results['status'] = 'verified'
            elif results['files_verified'] > 0:
                results['status'] = 'partial'
            else:
                results['status'] = 'failed'
            
            self.logger.info(f"Integrity verification completed: {results['status']}")
            
        except Exception as e:
            error_msg = f"Failed to verify integrity manifest: {e}"
            results['errors'].append(error_msg)
            self.logger.error(error_msg)
        
        return results
    
    def verify_single_file(self, file_path: str, expected_hashes: Dict[str, str]) -> Dict[str, Any]:
        """
        Verify a single file against expected hash values.
        
        Args:
            file_path: Path to the file to verify
            expected_hashes: Dictionary of algorithm -> hash pairs
            
        Returns:
            Dict[str, Any]: Verification result
        """
        result = {
            'file_path': file_path,
            'status': 'unknown',
            'verified_at': datetime.now().isoformat(),
            'issues': [],
            'hash_results': {}
        }
        
        try:
            if not os.path.exists(file_path):
                result['status'] = 'missing'
                result['issues'].append('File not found')
                return result
            
            # Calculate current hashes
            current_hashes = self.hash_utils.calculate_multiple_hashes(
                file_path, list(expected_hashes.keys())
            )
            
            # Compare hashes
            all_match = True
            for algorithm, expected_hash in expected_hashes.items():
                current_hash = current_hashes.get(algorithm)
                matches = current_hash == expected_hash if current_hash else False
                
                result['hash_results'][algorithm] = {
                    'expected': expected_hash,
                    'current': current_hash,
                    'matches': matches
                }
                
                if not matches:
                    all_match = False
                    result['issues'].append(f"{algorithm} hash mismatch")
            
            result['status'] = 'verified' if all_match else 'failed'
            
        except Exception as e:
            result['status'] = 'error'
            result['issues'].append(f"Verification error: {e}")
            self.logger.error(f"Failed to verify file {file_path}: {e}")
        
        return result
    
    def generate_integrity_report(self, verification_results: Dict[str, Any], output_file: str = None) -> Optional[str]:
        """
        Generate a human-readable integrity report.
        
        Args:
            verification_results: Results from verify_integrity_manifest
            output_file: Output report file path (auto-generated if None)
            
        Returns:
            str: Path to the report file, None if failed
        """
        try:
            if output_file is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"integrity_report_{timestamp}.txt"
            
            with open(output_file, 'w') as f:
                f.write("SEA Integrity Verification Report\n")
                f.write("=" * 40 + "\n\n")
                
                f.write(f"Verification Date: {verification_results['verified_at']}\n")
                f.write(f"Manifest File: {verification_results['manifest_file']}\n")
                f.write(f"Overall Status: {verification_results['status'].upper()}\n\n")
                
                f.write("Summary:\n")
                f.write(f"  Files Checked: {verification_results['files_checked']}\n")
                f.write(f"  Files Verified: {verification_results['files_verified']}\n")
                f.write(f"  Files Failed: {verification_results['files_failed']}\n")
                f.write(f"  Files Missing: {verification_results['files_missing']}\n\n")
                
                if verification_results['errors']:
                    f.write("Errors:\n")
                    for error in verification_results['errors']:
                        f.write(f"  - {error}\n")
                    f.write("\n")
                
                # Detailed results
                f.write("Detailed Results:\n")
                f.write("-" * 20 + "\n")
                
                for file_path, details in verification_results['details'].items():
                    f.write(f"\nFile: {file_path}\n")
                    f.write(f"Status: {details['status'].upper()}\n")
                    
                    if details['issues']:
                        f.write("Issues:\n")
                        for issue in details['issues']:
                            f.write(f"  - {issue}\n")
            
            self.logger.info(f"Integrity report generated: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Failed to generate integrity report: {e}")
            return None