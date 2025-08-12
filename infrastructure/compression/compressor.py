import gzip
import json
import os
import tempfile
from typing import Dict, Any, Optional

class StreamingJSONCompressor:
    """
    Handles real-time JSON compression and streaming for evidence collection.
    Creates compressed JSON files that can be written to incrementally.
    """
    
    def __init__(self, output_path: str, filename_prefix: str = "sea_output"):
        """
        Initialize the streaming JSON compressor.
        
        Args:
            output_path (str): Directory to save the compressed file
            filename_prefix (str): Prefix for the output filename
        """
        self.output_path = output_path
        self.filename_prefix = filename_prefix
        self.temp_file = None
        self.gz_file = None
        self.final_path = None
        self.is_initialized = False
        self.data_sections_written = []
        self.initial_metadata = None
        
    def initialize(self, metadata: Dict[str, Any]) -> str:
        """
        Initialize the compressed JSON file with metadata.
        
        Args:
            metadata (dict): Initial metadata to write
            
        Returns:
            str: Path to the final compressed file
        """
        import datetime
        import socket
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        hostname = socket.gethostname()
        
        # Create final output path
        self.final_path = os.path.join(
            self.output_path, 
            f"{self.filename_prefix}_{hostname}_{timestamp}.json.gz"
        )
        
        # Create temporary file for writing
        self.temp_file = tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.json.gz')
        
        # Set the internal filename to match the final output filename (without .gz extension)
        internal_filename = f"{self.filename_prefix}_{hostname}_{timestamp}.json"
        self.gz_file = gzip.GzipFile(fileobj=self.temp_file, mode='wb', filename=internal_filename)
        
        # Store initial metadata for potential updates
        self.initial_metadata = metadata.copy()
        
        # Write initial JSON structure with proper opening
        metadata_json = json.dumps(metadata, indent=4).replace('\n', '\n    ')
        json_str = '{\n    "metadata": ' + metadata_json + ',\n    "data": {'
        
        self.gz_file.write(json_str.encode('utf-8'))
        self.is_initialized = True
        
        return self.final_path
    

    

    
    def append_data_section(self, section_name: str, section_data: Any) -> None:
        """
        Append a data section to the compressed JSON file.
        
        Args:
            section_name (str): Name of the data section
            section_data: Data to append
        """
        if not self.is_initialized:
            raise RuntimeError("Compressor not initialized. Call initialize() first.")
        
        # Add comma and newline if this is not the first data section
        if self.data_sections_written:
            self.gz_file.write(b',\n')
        else:
            self.gz_file.write(b'\n')  # Add newline for first section
        
        # Write the data section with proper indentation
        section_json = json.dumps({section_name: section_data}, indent=8)[1:-1]  # Remove outer braces
        self.gz_file.write(section_json.encode('utf-8'))
        
        self.data_sections_written.append(section_name)
        
        # Flush to ensure data is written
        self.gz_file.flush()
    

    
    def finalize(self) -> str:
        """
        Finalize the compressed JSON file and move it to the final location.
        
        Returns:
            str: Path to the finalized compressed file
        """
        if not self.is_initialized:
            raise RuntimeError("Compressor not initialized. Call initialize() first.")
        
        # Close the data section and root object
        self.gz_file.write(b'\n    }\n}')
        
        # Close files
        self.gz_file.close()
        self.temp_file.close()
        
        # Move temporary file to final location
        import shutil
        shutil.move(self.temp_file.name, self.final_path)
        
        return self.final_path
    

    
    def cleanup(self) -> None:
        """
        Clean up temporary files in case of error.
        """
        try:
            if self.gz_file:
                self.gz_file.close()
            if self.temp_file:
                self.temp_file.close()
                if os.path.exists(self.temp_file.name):
                    os.unlink(self.temp_file.name)
        except Exception:
            pass  # Ignore cleanup errors
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.cleanup()
        else:
            try:
                self.finalize()
            except Exception:
                self.cleanup()
                raise

def get_compressed_file_size(file_path: str) -> Optional[int]:
    """
    Get the size of a compressed file.
    
    Args:
        file_path (str): Path to the compressed file
        
    Returns:
        int: File size in bytes, or None if file doesn't exist
    """
    try:
        return os.path.getsize(file_path)
    except OSError:
        return None

def verify_compressed_json(file_path: str) -> bool:
    """
    Verify that a compressed JSON file is valid.
    
    Args:
        file_path (str): Path to the compressed JSON file
        
    Returns:
        bool: True if file is valid, False otherwise
    """
    try:
        with gzip.open(file_path, 'rt', encoding='utf-8') as f:
            json.load(f)
        return True
    except Exception:
        return False