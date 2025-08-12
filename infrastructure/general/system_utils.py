"""System utilities for SEA infrastructure."""

import os
import sys
import platform
import psutil
import subprocess
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from infrastructure.logging import get_logger
from infrastructure.logging.logger import log_command


class SystemUtils:
    """System-level utilities for SEA operations."""
    
    def __init__(self):
        """Initialize system utilities."""
        self.logger = get_logger()
    
    @staticmethod
    def get_executable_directory():
        """
        Get the directory where the main executable or script is located.
        This works for both Python scripts and compiled binaries.
        
        Returns:
            str: Path to the executable directory
        """
        try:
            # For compiled binaries (PyInstaller, etc.)
            if hasattr(sys, '_MEIPASS'):
                # Running as a compiled binary
                return os.path.dirname(sys.executable)
            else:
                # Running as a Python script - use the directory of main.py
                main_module = sys.modules.get('__main__')
                if main_module and hasattr(main_module, '__file__') and main_module.__file__:
                    return os.path.dirname(os.path.abspath(main_module.__file__))
                else:
                    # Fallback to current working directory
                    return os.getcwd()
        except Exception:
            # Ultimate fallback to current working directory
            return os.getcwd()
    
    @staticmethod
    def get_binary_path(binary_name: str) -> str:
        """
        Get the path to a binary file in the bin directory.
        This works for both development and compiled environments.
        
        Args:
            binary_name (str): Name of the binary file
            
        Returns:
            str: Full path to the binary file
        """
        executable_dir = SystemUtils.get_executable_directory()
        return os.path.join(executable_dir, 'bin', binary_name)
    
    @staticmethod
    def get_resource_path(resource_path: str) -> str:
        """
        Get the path to a resource file.
        This works for both development and compiled environments.
        
        Args:
            resource_path (str): Relative path to the resource from the executable directory
            
        Returns:
            str: Full path to the resource file
        """
        executable_dir = SystemUtils.get_executable_directory()
        return os.path.join(executable_dir, resource_path)
    
    def get_system_info(self) -> Dict[str, Any]:
        """
        Get comprehensive system information.
        
        Returns:
            Dict[str, Any]: System information
        """
        try:
            info = {
                'platform': {
                    'system': platform.system(),
                    'release': platform.release(),
                    'version': platform.version(),
                    'machine': platform.machine(),
                    'processor': platform.processor(),
                    'architecture': platform.architecture(),
                    'node': platform.node()
                },
                'python': {
                    'version': sys.version,
                    'executable': sys.executable,
                    'path': sys.path[:5]  # First 5 paths only
                },
                'memory': {
                    'total': psutil.virtual_memory().total,
                    'available': psutil.virtual_memory().available,
                    'percent': psutil.virtual_memory().percent
                },
                'disk': {},
                'cpu': {
                    'count': psutil.cpu_count(),
                    'count_logical': psutil.cpu_count(logical=True),
                    'percent': psutil.cpu_percent(interval=1)
                },
                'timestamp': datetime.now().isoformat()
            }
            
            # Get disk usage for all mounted drives
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    info['disk'][partition.device] = {
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': (usage.used / usage.total) * 100
                    }
                except PermissionError:
                    # Skip drives that can't be accessed
                    continue
            
            return info
            
        except Exception as e:
            self.logger.error(f"Failed to get system info: {e}")
            return {}
    
    def check_disk_space(self, path: str, required_bytes: int = None) -> Dict[str, Any]:
        """
        Check available disk space for a given path.
        
        Args:
            path: Path to check
            required_bytes: Required space in bytes (optional)
            
        Returns:
            Dict[str, Any]: Disk space information
        """
        try:
            usage = psutil.disk_usage(path)
            
            result = {
                'path': path,
                'total_bytes': usage.total,
                'used_bytes': usage.used,
                'free_bytes': usage.free,
                'used_percent': (usage.used / usage.total) * 100,
                'free_percent': (usage.free / usage.total) * 100
            }
            
            if required_bytes:
                result['required_bytes'] = required_bytes
                result['sufficient_space'] = usage.free >= required_bytes
                result['shortage_bytes'] = max(0, required_bytes - usage.free)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to check disk space for {path}: {e}")
            return {'error': str(e)}
    
    def get_process_info(self, pid: int = None) -> Dict[str, Any]:
        """
        Get information about a process (current process if pid is None).
        
        Args:
            pid: Process ID (current process if None)
            
        Returns:
            Dict[str, Any]: Process information
        """
        try:
            if pid is None:
                process = psutil.Process()
            else:
                process = psutil.Process(pid)
            
            with process.oneshot():
                info = {
                    'pid': process.pid,
                    'name': process.name(),
                    'status': process.status(),
                    'create_time': process.create_time(),
                    'cpu_percent': process.cpu_percent(),
                    'memory_info': process.memory_info()._asdict(),
                    'memory_percent': process.memory_percent(),
                    'num_threads': process.num_threads(),
                    'cmdline': process.cmdline(),
                    'cwd': process.cwd() if hasattr(process, 'cwd') else None
                }
            
            return info
            
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to get process info for PID {pid}: {e}")
            return {'error': str(e)}
    
    def run_command(self, command: List[str], timeout: int = 30, capture_output: bool = True) -> Dict[str, Any]:
        """
        Run a system command safely with comprehensive logging.
        
        Args:
            command: Command and arguments as a list
            timeout: Timeout in seconds
            capture_output: Whether to capture stdout/stderr
            
        Returns:
            Dict[str, Any]: Command execution result
        """
        result = {
            'command': command,
            'success': False,
            'return_code': None,
            'stdout': '',
            'stderr': '',
            'execution_time': 0,
            'error': None
        }
        
        try:
            start_time = datetime.now()
            
            process = subprocess.run(
                command,
                capture_output=capture_output,
                text=True,
                timeout=timeout,
                check=False
            )
            
            end_time = datetime.now()
            result['execution_time'] = (end_time - start_time).total_seconds()
            result['return_code'] = process.returncode
            result['success'] = process.returncode == 0
            
            if capture_output:
                result['stdout'] = process.stdout
                result['stderr'] = process.stderr
            
            # Log command execution with comprehensive details
            log_command(
                command=command,
                shell=False,
                output=result['stdout'] if capture_output else None,
                error=result['stderr'] if capture_output and result['stderr'] else None
            )
            
        except subprocess.TimeoutExpired:
            result['error'] = f"Command timed out after {timeout} seconds"
            self.logger.error(f"Command timeout: {' '.join(command)}")
            # Log the timeout as a command execution with error
            log_command(
                command=command,
                shell=False,
                output=None,
                error=result['error']
            )
        except Exception as e:
            result['error'] = str(e)
            self.logger.error(f"Command execution failed: {e}")
            # Log the failed command execution
            log_command(
                command=command,
                shell=False,
                output=None,
                error=result['error']
            )
        
        return result
    
    def check_admin_privileges(self) -> bool:
        """
        Check if the current process has administrator privileges.
        
        Returns:
            bool: True if running with admin privileges
        """
        try:
            if platform.system() == 'Windows':
                import ctypes
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                return os.geteuid() == 0
        except Exception as e:
            self.logger.error(f"Failed to check admin privileges: {e}")
            return False
    
    def get_environment_info(self) -> Dict[str, Any]:
        """
        Get relevant environment information.
        
        Returns:
            Dict[str, Any]: Environment information
        """
        try:
            # Get relevant environment variables (excluding sensitive ones)
            relevant_vars = [
                'PATH', 'PYTHONPATH', 'HOME', 'USER', 'USERNAME',
                'COMPUTERNAME', 'PROCESSOR_ARCHITECTURE', 'OS',
                'TEMP', 'TMP', 'APPDATA', 'LOCALAPPDATA'
            ]
            
            env_info = {
                'variables': {},
                'python_executable': sys.executable,
                'working_directory': os.getcwd(),
                'script_directory': os.path.dirname(os.path.abspath(__file__))
            }
            
            for var in relevant_vars:
                value = os.environ.get(var)
                if value:
                    env_info['variables'][var] = value
            
            return env_info
            
        except Exception as e:
            self.logger.error(f"Failed to get environment info: {e}")
            return {}
    
    def format_bytes(self, bytes_value: int) -> str:
        """
        Format bytes into human-readable format.
        
        Args:
            bytes_value: Number of bytes
            
        Returns:
            str: Formatted string (e.g., "1.5 GB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} PB"
    
    def format_duration(self, seconds: float) -> str:
        """
        Format duration in seconds to human-readable format.
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            str: Formatted duration (e.g., "2h 30m 15s")
        """
        if seconds < 60:
            return f"{seconds:.1f}s"
        
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        
        if minutes < 60:
            return f"{minutes}m {remaining_seconds:.1f}s"
        
        hours = minutes // 60
        remaining_minutes = minutes % 60
        
        if hours < 24:
            return f"{hours}h {remaining_minutes}m {remaining_seconds:.1f}s"
        
        days = hours // 24
        remaining_hours = hours % 24
        
        return f"{days}d {remaining_hours}h {remaining_minutes}m"
    
    def get_available_memory(self) -> int:
        """
        Get available system memory in bytes.
        
        Returns:
            int: Available memory in bytes
        """
        try:
            return psutil.virtual_memory().available
        except Exception as e:
            self.logger.error(f"Failed to get available memory: {e}")
            return 0
    
    def estimate_memory_usage(self, file_size: int, compression_ratio: float = 0.3) -> int:
        """
        Estimate memory usage for processing a file.
        
        Args:
            file_size: Size of the file in bytes
            compression_ratio: Expected compression ratio (0.0 to 1.0)
            
        Returns:
            int: Estimated memory usage in bytes
        """
        # Rough estimation: file size + compressed size + processing overhead
        compressed_size = int(file_size * compression_ratio)
        processing_overhead = int(file_size * 0.1)  # 10% overhead
        
        return file_size + compressed_size + processing_overhead