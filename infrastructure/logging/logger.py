import os
import sys
import logging
import datetime
import socket
import inspect
import json
import traceback
import tempfile
from pathlib import Path


class SafeFileHandler(logging.FileHandler):
    """
    A file handler that gracefully handles I/O errors without crashing the application.
    """
    
    def __init__(self, filename, mode='a', encoding=None, delay=False):
        self.creation_failed = False
        try:
            super().__init__(filename, mode, encoding, delay)
        except (OSError, IOError) as e:
            # If we can't create the file handler, mark as failed but still initialize
            print(f"Warning: Could not create file handler for {filename}: {e}", file=sys.stderr)
            self.creation_failed = True
            # Try to initialize with a dummy stream to prevent crashes
            try:
                super().__init__(filename, mode, encoding, delay=True)
            except:
                # If that also fails, create a minimal handler
                self.stream = None
    
    def emit(self, record):
        """
        Emit a record, handling I/O errors gracefully.
        """
        if getattr(self, 'creation_failed', False):
            # If creation failed, don't try to emit to file
            return
            
        try:
            if self.stream is not None and not getattr(self.stream, 'closed', False):
                super().emit(record)
                # Force flush to ensure data is written to disk immediately
                self.flush()
        except (OSError, IOError, ValueError) as e:
            # Handle I/O errors without crashing
            try:
                print(f"Logging error: {e}", file=sys.stderr)
            except:
                pass  # Even stderr might fail, so ignore all errors
    
    def flush(self):
        """
        Flush the stream, handling I/O errors gracefully.
        """
        try:
            if self.stream is not None and not getattr(self.stream, 'closed', False):
                super().flush()
        except (OSError, IOError, ValueError):
            pass  # Ignore errors during flush
    
    def close(self):
        """
        Close the handler gracefully.
        """
        try:
            if self.stream is not None:
                super().close()
        except (OSError, IOError, ValueError):
            pass  # Ignore errors during close


class SafeStreamHandler(logging.StreamHandler):
    """
    A stream handler that gracefully handles I/O errors without crashing the application.
    """
    
    def __init__(self, stream=None):
        try:
            super().__init__(stream)
        except (OSError, IOError) as e:
            print(f"Warning: Could not create stream handler: {e}", file=sys.stderr)
            self.stream = None
    
    def emit(self, record):
        """
        Emit a record, handling I/O errors gracefully.
        """
        try:
            if self.stream is not None and not getattr(self.stream, 'closed', False):
                super().emit(record)
        except (OSError, IOError, ValueError, BrokenPipeError) as e:
            # Handle I/O errors without crashing
            try:
                # Try to write to stderr as fallback
                if self.stream != sys.stderr:
                    print(f"Logging error: {e}", file=sys.stderr)
            except:
                pass  # Even stderr might fail, so ignore all errors
    
    def flush(self):
        """
        Flush the stream, handling I/O errors gracefully.
        """
        try:
            if self.stream is not None and not getattr(self.stream, 'closed', False):
                super().flush()
        except (OSError, IOError, ValueError, BrokenPipeError):
            pass  # Ignore errors during flush
    
    def close(self):
        """
        Close the handler gracefully.
        """
        try:
            if self.stream is not None:
                super().close()
        except (OSError, IOError, ValueError):
            pass  # Ignore errors during close

# Default log directory
# Determine the directory where the executable/script is located
# This ensures logs are created alongside the binary, not within the codebase
def _get_executable_directory():
    """
    Get the directory where the main executable or script is located.
    This works for both Python scripts and compiled binaries.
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

DEFAULT_LOG_DIR = os.path.join(_get_executable_directory(), 'logs')

# Global logger instance
_logger = None

# Command history for tracking executed commands
command_history = []

def initialize_logging(log_dir=None, log_level=logging.DEBUG):
    """
    Initialize the logging system.
    
    Args:
        log_dir (str, optional): Directory to store log files. Defaults to 'logs' in the application directory.
        log_level (int, optional): Logging level. Defaults to logging.INFO.
        
    Returns:
        logging.Logger: Configured logger instance.
    """
    global _logger
    
    # Clean up existing logger if it exists
    if _logger is not None:
        cleanup_logging()
    
    # Create logger
    logger = logging.getLogger('sea')
    logger.setLevel(log_level)
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Determine log directory
    if log_dir is None:
        log_dir = DEFAULT_LOG_DIR
    
    # Create log directory if it doesn't exist
    try:
        os.makedirs(log_dir, exist_ok=True)
    except OSError as e:
        print(f"Warning: Could not create log directory {log_dir}: {e}", file=sys.stderr)
        # Fall back to temp directory
        log_dir = tempfile.gettempdir()
    
    # Create timestamp for log file name
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    hostname = socket.gethostname()
    log_file = os.path.join(log_dir, f"sea_{hostname}_{timestamp}.log")
    
    try:
        # Create file handler with error handling
        file_handler = SafeFileHandler(log_file)
        file_handler.setLevel(log_level)
        
        # Create console handler with error handling
        console_handler = SafeStreamHandler()
        console_handler.setLevel(log_level)
        
        # Create formatter
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers to logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        # Store logger globally
        _logger = logger
        
        # Log initialization
        logger.info(f"Logging initialized. Log file: {log_file}")
        
    except Exception as e:
        print(f"Warning: Could not initialize file logging: {e}", file=sys.stderr)
        # Fall back to console-only logging
        try:
            console_handler = SafeStreamHandler()
            console_handler.setLevel(log_level)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
            _logger = logger
            logger.warning("File logging failed, using console-only logging")
        except Exception as e2:
            print(f"Critical: Could not initialize any logging: {e2}", file=sys.stderr)
            # Create a minimal logger that won't crash
            _logger = logging.getLogger('sea')
    
    return _logger

def get_logger():
    """
    Get the configured logger instance.
    If logging hasn't been initialized, initialize it with default settings.
    
    Returns:
        logging.Logger: Logger instance.
    """
    global _logger
    
    if _logger is None:
        return initialize_logging()
    
    # Check if logger has no handlers (which means it needs reinitialization)
    if _logger and len(_logger.handlers) == 0:
        _logger = None
        return initialize_logging()
    
    return _logger

def log_application_start():
    """
    Log application start with system information.
    """
    try:
        logger = get_logger()
        
        # Get system information
        hostname = socket.gethostname()
        try:
            # Try to get the actual network interface IP address
            # Create a socket connection to determine the local IP
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                # Connect to a remote address (doesn't actually send data)
                s.connect(("8.8.8.8", 80))
                ip_address = s.getsockname()[0]
        except:
            try:
                # Fallback to hostname resolution
                ip_address = socket.gethostbyname(hostname)
            except:
                ip_address = "Unknown"
        
        # Log application start
        logger.info(f"===== SEA Application Started =====")
        logger.info(f"Hostname: {hostname}")
        logger.info(f"IP Address: {ip_address}")
        logger.info(f"Python Version: {sys.version}")
        logger.info(f"Operating System: {os.name} - {sys.platform}")
        
        # All logging will be consolidated into the main log file
        logger.info("All logs (application, collection, commands) will be written to this single log file")
        return None
    except Exception as e:
        try:
            print(f"Logging error during application start: {e}", file=sys.stderr)
        except:
            pass
        return None

def log_command(command, shell=False, output=None, error=None):
    """
    Log a command execution with its output.
    
    Args:
        command (list or str): Command that was executed.
        shell (bool): Whether shell execution was used.
        output (str, optional): Command output.
        error (str, optional): Error message if command failed.
    """
    try:
        logger = get_logger()
        
        # Format command for logging
        if isinstance(command, list):
            cmd_str = ' '.join(command)
        else:
            cmd_str = command
        
        # Log command execution
        logger.info(f"Command executed: {cmd_str}")
        
        if error:
            logger.error(f"Command error: {error}")
        
        # Get caller info for command entry (maintaining compatibility)
        caller_info = _get_caller_info()
        
        # Create command entry for return (maintaining compatibility)
        command_entry = {
            'timestamp': datetime.datetime.now().isoformat(),
            'command': cmd_str,
            'shell': shell,
            'output': output,
            'error': error,
            'caller': caller_info
        }
        
        # Keep in memory for compatibility but don't write to separate file
        command_history.append(command_entry)
        
        return command_entry
    except Exception as e:
        try:
            print(f"Logging error during command logging: {e}", file=sys.stderr)
        except:
            pass
        return None

def log_collection_start(collection_options):
    """
    Log the start of a data collection process.
    
    Args:
        collection_options (dict): Dictionary of selected collection options.
    """
    try:
        logger = get_logger()
        
        # Log collection start with detailed information
        logger.info(f"===== Data Collection Started =====")
        
        # Log selected collection options with structured data
        enabled_options = [option for option, enabled in collection_options.items() if enabled]
        disabled_options = [option for option, enabled in collection_options.items() if not enabled]
        
        logger.info(f"COLLECTION_START: {json.dumps({
            'timestamp': datetime.datetime.now().isoformat(),
            'enabled_options': enabled_options,
            'disabled_options': disabled_options,
            'total_options': len(collection_options)
        })}")
        
        logger.info(f"Selected collection options: {', '.join(enabled_options)}")
        if disabled_options:
            logger.info(f"Disabled collection options: {', '.join(disabled_options)}")
    except Exception as e:
        try:
            print(f"Logging error during collection start: {e}", file=sys.stderr)
        except:
            pass

def log_collection_step(step_name, status="started", details=None):
    """
    Log a collection step with detailed information.
    
    Args:
        step_name (str): Name of the collection step.
        status (str): Status of the step (started, completed, failed).
        details (dict, optional): Additional details about the step.
    """
    try:
        logger = get_logger()
        
        # Log structured step information
        step_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'step_name': step_name,
            'status': status
        }
        
        if details:
            step_data['details'] = details
            
        logger.info(f"COLLECTION_STEP: {json.dumps(step_data)}")
        
        # Log human-readable message
        if status == "started":
            logger.info(f"Collection step started: {step_name}")
        elif status == "completed":
            logger.info(f"Collection step completed: {step_name}")
        elif status == "failed":
            logger.error(f"Collection step failed: {step_name}")
        else:
            logger.info(f"Collection step {status}: {step_name}")
            
        # Log additional details if provided
        if details:
            logger.info(f"Step details: {details}")
    except Exception as e:
        try:
            print(f"Logging error during collection step: {e}", file=sys.stderr)
        except:
            pass

def log_collection_complete(output_file, collection_stats=None):
    """
    Log the completion of data collection with comprehensive information.
    
    Args:
        output_file (str): Path to the output file.
        collection_stats (dict, optional): Statistics about the collection process.
    """
    try:
        logger = get_logger()
        
        logger.info(f"===== Data Collection Completed =====")
        
        # Gather file information
        file_info = {'path': output_file}
        try:
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file)
                file_info['size_bytes'] = file_size
                file_info['size_mb'] = round(file_size / (1024 * 1024), 2)
                file_info['exists'] = True
            else:
                file_info['exists'] = False
        except Exception:
            file_info['size_error'] = True
            
        # Log structured completion data
        completion_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'output_file': file_info
        }
        
        if collection_stats:
            completion_data['collection_stats'] = collection_stats
            
        logger.info(f"COLLECTION_COMPLETE: {json.dumps(completion_data)}")
        
        # Log human-readable information
        logger.info(f"Results saved to: {output_file}")
        if file_info.get('exists'):
            logger.info(f"Output file size: {file_info.get('size_bytes', 0)} bytes ({file_info.get('size_mb', 0)} MB)")
        else:
            logger.warning(f"Output file does not exist: {output_file}")
            
        if collection_stats:
            logger.info(f"Collection statistics: {collection_stats}")
    except Exception as e:
        try:
            print(f"Logging error during collection completion: {e}", file=sys.stderr)
        except:
            pass

def log_error(error_message, exception=None, context=None):
    """
    Log an error with optional exception details and context.
    
    Args:
        error_message (str): Error message.
        exception (Exception, optional): Exception object.
        context (dict, optional): Additional context information.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured error data
        error_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'error_message': error_message,
            'caller': caller_info
        }
        
        if exception:
            error_data['exception_type'] = type(exception).__name__
            error_data['exception_message'] = str(exception)
            
        if context:
            error_data['context'] = context
            
        logger.error(f"ERROR_EVENT: {json.dumps(error_data)}")
        
        # Log human-readable error message
        logger.error(error_message)
        
        # Log exception details if provided
        if exception:
            logger.error(f"Exception: {str(exception)}")
            logger.debug(f"Exception traceback: {traceback.format_exc()}")
            
        # Log context if provided
        if context:
            logger.debug(f"Error context: {context}")
            
    except Exception as e:
        try:
            print(f"Logging error during error logging: {e}", file=sys.stderr)
        except:
            pass

def log_application_exit(exit_code=0):
    """
    Log application exit and cleanup logging resources.
    
    Args:
        exit_code (int, optional): Exit code. Defaults to 0.
    """
    try:
        logger = get_logger()
        
        # Log application exit
        logger.info(f"===== SEA Application Exited (code: {exit_code}) =====")
    except Exception as e:
        try:
            print(f"Logging error during application exit: {e}", file=sys.stderr)
        except:
            pass
    finally:
        # Cleanup logging handlers to prevent file descriptor errors
        cleanup_logging()

def cleanup_logging():
    """
    Cleanup logging handlers and close file descriptors.
    This prevents "Bad file descriptor" errors during application shutdown.
    """
    global _logger
    
    if _logger is not None:
        try:
            # Get all handlers
            handlers = _logger.handlers[:]
            
            # Close and remove all handlers
            for handler in handlers:
                try:
                    # Flush any remaining data before closing
                    if hasattr(handler, 'flush'):
                        handler.flush()
                except (OSError, IOError, ValueError):
                    pass  # Ignore flush errors
                
                try:
                    handler.close()
                except (OSError, IOError, ValueError):
                    pass  # Ignore close errors
                
                try:
                    _logger.removeHandler(handler)
                except (OSError, IOError, ValueError):
                    pass  # Ignore removal errors
            
            # Clear all handlers
            _logger.handlers.clear()
            
        except Exception:
            # Ignore any errors during cleanup
            pass
        finally:
            # Reset logger
            _logger = None

def _get_caller_info():
    """
    Get information about the caller of a function.
    
    Returns:
        dict: Caller information.
    """
    stack = inspect.stack()
    
    # Look for the first frame that's not in this module
    caller_frame = None
    for frame in stack[1:]:
        if frame.filename != __file__:
            caller_frame = frame
            break
    
    if caller_frame:
        return {
            'file': os.path.basename(caller_frame.filename),
            'line': caller_frame.lineno,
            'function': caller_frame.function
        }
    
    return {'file': 'unknown', 'line': 0, 'function': 'unknown'}

def log_system_event(event_type, event_description, details=None):
    """
    Log a system event with structured data.
    
    Args:
        event_type (str): Type of system event (e.g., 'file_operation', 'network_operation', 'process_start').
        event_description (str): Description of the event.
        details (dict, optional): Additional event details.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured system event data
        event_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'event_type': event_type,
            'description': event_description,
            'caller': caller_info
        }
        
        if details:
            event_data['details'] = details
            
        logger.info(f"SYSTEM_EVENT: {json.dumps(event_data)}")
        
        # Log human-readable message
        logger.info(f"System event [{event_type}]: {event_description}")
        
        if details:
            logger.debug(f"Event details: {details}")
            
    except Exception as e:
        try:
            print(f"Logging error during system event logging: {e}", file=sys.stderr)
        except:
            pass

def log_file_operation(operation, file_path, success=True, error_message=None, details=None):
    """
    Log file operations with comprehensive details.
    
    Args:
        operation (str): Type of operation (e.g., 'read', 'write', 'delete', 'create').
        file_path (str): Path to the file.
        success (bool): Whether the operation was successful.
        error_message (str, optional): Error message if operation failed.
        details (dict, optional): Additional operation details.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured file operation data
        operation_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'operation': operation,
            'file_path': file_path,
            'success': success,
            'caller': caller_info
        }
        
        if error_message:
            operation_data['error_message'] = error_message
            
        if details:
            operation_data['details'] = details
            
        logger.info(f"FILE_OPERATION: {json.dumps(operation_data)}")
        
        # Log human-readable message
        status = "successful" if success else "failed"
        logger.info(f"File operation [{operation}] {status}: {file_path}")
        
        if error_message:
            logger.error(f"File operation error: {error_message}")
            
        if details:
            logger.debug(f"Operation details: {details}")
            
    except Exception as e:
        try:
            print(f"Logging error during file operation logging: {e}", file=sys.stderr)
        except:
            pass

def log_network_operation(operation, target, success=True, error_message=None, details=None):
    """
    Log network operations with comprehensive details.
    
    Args:
        operation (str): Type of operation (e.g., 'connect', 'request', 'download').
        target (str): Target of the operation (e.g., URL, IP address).
        success (bool): Whether the operation was successful.
        error_message (str, optional): Error message if operation failed.
        details (dict, optional): Additional operation details.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured network operation data
        operation_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'operation': operation,
            'target': target,
            'success': success,
            'caller': caller_info
        }
        
        if error_message:
            operation_data['error_message'] = error_message
            
        if details:
            operation_data['details'] = details
            
        logger.info(f"NETWORK_OPERATION: {json.dumps(operation_data)}")
        
        # Log human-readable message
        status = "successful" if success else "failed"
        logger.info(f"Network operation [{operation}] {status}: {target}")
        
        if error_message:
            logger.error(f"Network operation error: {error_message}")
            
        if details:
            logger.debug(f"Operation details: {details}")
            
    except Exception as e:
        try:
            print(f"Logging error during network operation logging: {e}", file=sys.stderr)
        except:
            pass

def log_security_event(event_type, description, severity="INFO", details=None):
    """
    Log security-related events with appropriate severity.
    
    Args:
        event_type (str): Type of security event (e.g., 'access_denied', 'permission_check', 'hash_verification').
        description (str): Description of the security event.
        severity (str): Severity level ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL').
        details (dict, optional): Additional security event details.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured security event data
        event_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'event_type': event_type,
            'description': description,
            'severity': severity,
            'caller': caller_info
        }
        
        if details:
            event_data['details'] = details
            
        logger.info(f"SECURITY_EVENT: {json.dumps(event_data)}")
        
        # Log human-readable message with appropriate level
        log_message = f"Security event [{event_type}]: {description}"
        
        if severity == "DEBUG":
            logger.debug(log_message)
        elif severity == "INFO":
            logger.info(log_message)
        elif severity == "WARNING":
            logger.warning(log_message)
        elif severity == "ERROR":
            logger.error(log_message)
        elif severity == "CRITICAL":
            logger.critical(log_message)
        else:
            logger.info(log_message)
            
        if details:
            logger.debug(f"Security event details: {details}")
            
    except Exception as e:
        try:
            print(f"Logging error during security event logging: {e}", file=sys.stderr)
        except:
            pass

def log_performance_metric(metric_name, value, unit=None, context=None):
    """
    Log performance metrics for monitoring and analysis.
    
    Args:
        metric_name (str): Name of the performance metric.
        value (float): Metric value.
        unit (str, optional): Unit of measurement.
        context (dict, optional): Additional context for the metric.
    """
    try:
        logger = get_logger()
        caller_info = _get_caller_info()
        
        # Log structured performance metric data
        metric_data = {
            'timestamp': datetime.datetime.now().isoformat(),
            'metric_name': metric_name,
            'value': value,
            'caller': caller_info
        }
        
        if unit:
            metric_data['unit'] = unit
            
        if context:
            metric_data['context'] = context
            
        logger.info(f"PERFORMANCE_METRIC: {json.dumps(metric_data)}")
        
        # Log human-readable message
        unit_str = f" {unit}" if unit else ""
        logger.debug(f"Performance metric [{metric_name}]: {value}{unit_str}")
        
        if context:
            logger.debug(f"Metric context: {context}")
            
    except Exception as e:
        try:
            print(f"Logging error during performance metric logging: {e}", file=sys.stderr)
        except:
            pass

# Command history file functionality removed - all logging consolidated into main log file