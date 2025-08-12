import os
import subprocess
import hashlib
import json
import gzip
import datetime
import socket
import pathlib


def run_command(command, shell=False):
    """
    Run a command and return its output.
    
    Args:
        command (list or str): Command to run.
        shell (bool): Whether to use shell execution.
        
    Returns:
        str: Command output.
        
    Raises:
        subprocess.CalledProcessError: If command fails.
    """
    # Import logging here to avoid circular imports
    from infrastructure.logging.logger import log_command
    
    output = None
    error = None
    
    try:
        result = subprocess.check_output(command, stderr=subprocess.STDOUT, shell=shell, universal_newlines=True)
        output = result.strip()
        
        # Log successful command execution
        log_command(command, shell, output=output)
        
        return output
    except subprocess.CalledProcessError as e:
        # Format error message
        error = f"Error: {e.output.strip()}"
        
        # Log failed command execution
        log_command(command, shell, error=error)
        
        return error


def calculate_file_hash(file_path, hash_type="sha256"):
    """
    Calculate hash for a file.
    
    Args:
        file_path (str): Path to the file.
        hash_type (str): Hash algorithm to use (md5, sha1, sha256).
        
    Returns:
        str: Calculated hash or error message.
    """
    try:
        hash_algorithms = {
            "md5": hashlib.md5(),
            "sha1": hashlib.sha1(),
            "sha256": hashlib.sha256()
        }
        
        if hash_type not in hash_algorithms:
            return f"Error: Unsupported hash type {hash_type}"
        
        hasher = hash_algorithms[hash_type]
        
        with open(file_path, 'rb') as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
                
        return hasher.hexdigest()
    except Exception as e:
        return f"Error: {str(e)}"


def save_json_data(data, output_path, filename=None):
    """
    Save data to a JSON file.
    
    Args:
        data (dict): Data to save.
        output_path (str): Directory to save the file.
        filename (str, optional): Filename to use. If None, generate a filename.
        
    Returns:
        str: Path to the saved file.
        
    Raises:
        IOError: If file cannot be written.
    """
    if filename is None:
        # Generate filename with timestamp and hostname
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        hostname = socket.gethostname()
        filename = f"sea_output_{hostname}_{timestamp}.json"
    
    # Ensure output directory exists
    os.makedirs(output_path, exist_ok=True)
    
    # Full path to output file
    output_file = os.path.join(output_path, filename)
    
    # Write data to file
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=4)
    
    return output_file


def parse_file_content(file_path):
    """
    Parse file content based on file extension.
    
    Args:
        file_path (str): Path to the file.
        
    Returns:
        dict or str: Parsed content or raw content.
    """
    try:
        file_path_obj = pathlib.Path(file_path)
        file_ext = file_path_obj.suffix.lower()
        
        if file_ext == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        elif file_path.endswith('.json.gz'):
            with gzip.open(file_path, 'rt', encoding='utf-8') as f:
                return json.load(f)
        else:
            # For other file types, return raw content
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
    except Exception as e:
        return f"Error parsing file: {str(e)}"


def format_timestamp(timestamp):
    """
    Format a timestamp string into a human-readable format.
    
    Args:
        timestamp (str): Timestamp string in format YYYYMMDD_HH_MM_SS.
        
    Returns:
        str: Formatted timestamp.
    """
    try:
        dt = datetime.datetime.strptime(timestamp, "%Y%m%d_%H_%M_%S")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return timestamp  # Return original if parsing fails


def get_file_metadata(file_path):
    """
    Get metadata for a file.
    
    Args:
        file_path (str): Path to the file.
        
    Returns:
        dict: File metadata.
    """
    try:
        file_stat = os.stat(file_path)
        file_path_obj = pathlib.Path(file_path)
        
        return {
            "name": file_path_obj.name,
            "path": str(file_path_obj.absolute()),
            "size": file_stat.st_size,
            "created": datetime.datetime.fromtimestamp(file_stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
            "modified": datetime.datetime.fromtimestamp(file_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "accessed": datetime.datetime.fromtimestamp(file_stat.st_atime).strftime("%Y-%m-%d %H:%M:%S"),
            "is_dir": os.path.isdir(file_path),
            "extension": file_path_obj.suffix,
        }
    except Exception as e:
        return {"error": str(e)}