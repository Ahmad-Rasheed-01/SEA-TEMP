"""Centralized error handling and user feedback system."""

from datetime import datetime
from PyQt5.QtCore import QObject, pyqtSignal

# Import existing dialog classes
try:
    from ..dialogs.error_dialog import (
        ErrorDialog, CollectionErrorDialog, FileErrorDialog,
        NetworkErrorDialog, PermissionErrorDialog, CriticalErrorDialog
    )
except ImportError:
    # Fallback if specific error dialogs don't exist
    from ..dialogs.error_dialog import ErrorDialog
    CollectionErrorDialog = ErrorDialog
    FileErrorDialog = ErrorDialog
    NetworkErrorDialog = ErrorDialog
    PermissionErrorDialog = ErrorDialog
    CriticalErrorDialog = ErrorDialog


class ErrorManager(QObject):
    """Centralized error handling and user feedback system."""
    
    error_occurred = pyqtSignal(str, str, str)  # error_type, message, details
    critical_error = pyqtSignal(str, str)  # message, details
    
    def __init__(self, main_window=None):
        super().__init__()
        self.main_window = main_window
        self.error_history = []
        self.max_history = 100  # Limit error history to prevent memory issues
    
    def handle_error(self, error_type, message, details=None, context=None, show_dialog=True):
        """Handle errors with appropriate user feedback.
        
        Args:
            error_type (str): Type of error ('collection', 'file', 'network', 'permission', 'critical')
            message (str): User-friendly error message
            details (str, optional): Technical details for debugging
            context (dict, optional): Additional context information
            show_dialog (bool): Whether to show error dialog to user
            
        Returns:
            dict: Error information that was logged
        """
        error_info = {
            'type': error_type,
            'message': message,
            'details': details or '',
            'context': context or {},
            'timestamp': datetime.now().isoformat()
        }
        
        # Add to history (with size limit)
        self.error_history.append(error_info)
        if len(self.error_history) > self.max_history:
            self.error_history.pop(0)
        
        # Emit signals
        self.error_occurred.emit(error_type, message, details or '')
        
        if error_type == 'critical':
            self.critical_error.emit(message, details or '')
        
        # Show dialog if requested
        if show_dialog and self.main_window:
            return self._show_error_dialog(error_type, message, details)
        
        return error_info
    
    def _show_error_dialog(self, error_type, message, details=None):
        """Show appropriate error dialog based on error type."""
        dialog_map = {
            'collection': CollectionErrorDialog,
            'file': FileErrorDialog,
            'network': NetworkErrorDialog,
            'permission': PermissionErrorDialog,
            'critical': CriticalErrorDialog
        }
        
        dialog_class = dialog_map.get(error_type, ErrorDialog)
        
        try:
            dialog = dialog_class(
                parent=self.main_window,
                error_message=message,
                details=details
            )
            result = dialog.exec_()
            return {'dialog_result': result, 'dialog_type': error_type}
        except Exception as e:
            # Fallback to basic ErrorDialog if specific dialog creation fails
            try:
                dialog = ErrorDialog(
                    parent=self.main_window,
                    error_message=f"{error_type.title()} Error: {message}",
                    details=details
                )
                result = dialog.exec_()
                return {'dialog_result': result, 'dialog_type': 'fallback', 'fallback_error': str(e)}
            except Exception as fallback_error:
                # Last resort: log error without showing dialog
                print(f"Critical error dialog failure: {str(fallback_error)}")
                print(f"Original error: {error_type} - {message}")
                return {'dialog_result': None, 'dialog_type': 'failed', 'fallback_error': str(fallback_error)}
    
    def handle_exception(self, exception, context=None, show_dialog=True):
        """Handle Python exceptions with automatic error type detection.
        
        Args:
            exception (Exception): The exception that occurred
            context (dict, optional): Additional context information
            show_dialog (bool): Whether to show error dialog
            
        Returns:
            dict: Error information that was logged
        """
        error_type = self._classify_exception(exception)
        message = self._format_exception_message(exception)
        details = f"{type(exception).__name__}: {str(exception)}"
        
        return self.handle_error(error_type, message, details, context, show_dialog)
    
    def _classify_exception(self, exception):
        """Classify exception type for appropriate handling."""
        exception_type = type(exception).__name__
        
        if exception_type in ['FileNotFoundError', 'PermissionError', 'OSError']:
            return 'file'
        elif exception_type in ['ConnectionError', 'TimeoutError', 'URLError']:
            return 'network'
        elif exception_type in ['PermissionError', 'AccessDenied']:
            return 'permission'
        elif exception_type in ['MemoryError', 'SystemError', 'KeyboardInterrupt']:
            return 'critical'
        else:
            return 'collection'  # Default for collection-related errors
    
    def _format_exception_message(self, exception):
        """Format exception into user-friendly message."""
        exception_type = type(exception).__name__
        
        message_map = {
            'FileNotFoundError': 'Required file or directory not found',
            'PermissionError': 'Permission denied - insufficient privileges',
            'ConnectionError': 'Network connection failed',
            'TimeoutError': 'Operation timed out',
            'MemoryError': 'Insufficient memory to complete operation',
            'KeyboardInterrupt': 'Operation cancelled by user'
        }
        
        return message_map.get(exception_type, f"An error occurred: {str(exception)}")
    
    def get_error_history(self, error_type=None, limit=None):
        """Get error history, optionally filtered by type.
        
        Args:
            error_type (str, optional): Filter by specific error type
            limit (int, optional): Limit number of results
            
        Returns:
            list: List of error information dictionaries
        """
        history = self.error_history
        
        if error_type:
            history = [err for err in history if err['type'] == error_type]
        
        if limit:
            history = history[-limit:]
        
        return history
    
    def clear_error_history(self):
        """Clear all error history."""
        self.error_history.clear()
    
    def get_error_summary(self):
        """Get summary of error types and counts.
        
        Returns:
            dict: Error type counts and recent errors
        """
        type_counts = {}
        for error in self.error_history:
            error_type = error['type']
            type_counts[error_type] = type_counts.get(error_type, 0) + 1
        
        return {
            'total_errors': len(self.error_history),
            'type_counts': type_counts,
            'recent_errors': self.error_history[-5:] if self.error_history else []
        }
    
    def export_error_log(self, file_path):
        """Export error history to file for debugging.
        
        Args:
            file_path (str): Path to save error log
        """
        import json
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump({
                    'export_timestamp': datetime.now().isoformat(),
                    'total_errors': len(self.error_history),
                    'errors': self.error_history
                }, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            self.handle_error('file', f"Failed to export error log: {str(e)}", show_dialog=False)
            return False