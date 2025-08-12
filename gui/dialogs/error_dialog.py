"""Error dialog for standardized error presentation."""

from PyQt5.QtWidgets import QMessageBox, QTextEdit, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt
from .base_dialog import BaseDialog


class ErrorDialog(BaseDialog):
    """Dialog for displaying error messages with consistent styling."""
    
    def __init__(self, parent=None, title="Error", message="An error occurred", 
                 details=None, error_type="general"):
        self.details = details
        self.error_type = error_type
        
        super().__init__(parent, title, message, QMessageBox.Critical)
        
        # Clear default buttons to avoid duplicates
        self.setStandardButtons(QMessageBox.NoButton)
        
        if details:
            self._add_details_section()
        
        self._setup_buttons()
    
    def _add_details_section(self):
        """Add expandable details section for error details."""
        self.setDetailedText(self.details)
    
    def _setup_buttons(self):
        """Setup error dialog buttons."""
        # Add OK button
        self.ok_btn = self.add_styled_button("OK", QMessageBox.AcceptRole, "primary")
        
        # Add Report button for critical errors
        if self.error_type == "critical":
            self.report_btn = self.add_styled_button("Report Issue", QMessageBox.ActionRole, "warning")
    
    def show_and_handle(self):
        """Show dialog and handle button clicks.
        
        Returns:
            str: Action taken ('ok', 'report')
        """
        result = self.show_and_exec()
        clicked_button = self.clickedButton()
        
        if hasattr(self, 'report_btn') and clicked_button == self.report_btn:
            return 'report'
        
        return 'ok'


class CollectionErrorDialog(ErrorDialog):
    """Specialized error dialog for collection errors."""
    
    def __init__(self, parent=None, error_message="", task_name="", details=None):
        title = "Collection Error"
        if task_name:
            message = f"An error occurred during {task_name}:\n\n{error_message}"
        else:
            message = f"An error occurred during data collection:\n\n{error_message}"
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            details=details,
            error_type="collection"
        )


class FileErrorDialog(ErrorDialog):
    """Specialized error dialog for file operation errors."""
    
    def __init__(self, parent=None, operation="", file_path="", error_message="", details=None):
        title = "File Error"
        message = f"Failed to {operation}:\n{file_path}\n\nError: {error_message}"
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            details=details,
            error_type="file"
        )


class NetworkErrorDialog(ErrorDialog):
    """Specialized error dialog for network errors."""
    
    def __init__(self, parent=None, operation="", error_message="", details=None):
        title = "Network Error"
        message = f"Network error during {operation}:\n\n{error_message}"
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            details=details,
            error_type="network"
        )


class PermissionErrorDialog(ErrorDialog):
    """Specialized error dialog for permission errors."""
    
    def __init__(self, parent=None, operation="", resource="", details=None):
        title = "Permission Error"
        message = f"Permission denied while trying to {operation}:\n{resource}\n\nPlease check your permissions and try again."
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            details=details,
            error_type="permission"
        )


class CriticalErrorDialog(ErrorDialog):
    """Specialized error dialog for critical system errors."""
    
    def __init__(self, parent=None, error_message="", details=None):
        title = "Critical Error"
        message = f"A critical error has occurred:\n\n{error_message}\n\nThe application may need to be restarted."
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            details=details,
            error_type="critical"
        )