"""Confirmation dialog for user confirmations."""

from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtCore import Qt
from .base_dialog import BaseDialog


class ConfirmationDialog(BaseDialog):
    """Dialog for user confirmations with consistent styling."""
    
    def __init__(self, parent=None, title="Confirmation", message="Are you sure?", 
                 confirm_text="Yes", cancel_text="No", default_cancel=True):
        super().__init__(parent, title, message, QMessageBox.Question)
        
        self.confirm_text = confirm_text
        self.cancel_text = cancel_text
        self.default_cancel = default_cancel
        
        self._setup_buttons()
    
    def _setup_buttons(self):
        """Setup confirmation and cancel buttons."""
        # Add confirm button (typically dangerous action)
        self.confirm_btn = self.add_styled_button(self.confirm_text, QMessageBox.YesRole, "danger")
        
        # Add cancel button (safe action)
        self.cancel_btn = self.add_styled_button(self.cancel_text, QMessageBox.NoRole, "default")
        
        # Set default button
        if self.default_cancel:
            self.setDefaultButton(self.cancel_btn)
        else:
            self.setDefaultButton(self.confirm_btn)
    
    def show_and_confirm(self):
        """Show dialog and return confirmation result.
        
        Returns:
            bool: True if confirmed, False if cancelled
        """
        result = self.show_and_exec()
        clicked_button = self.clickedButton()
        
        return clicked_button == self.confirm_btn


class ExitConfirmationDialog(ConfirmationDialog):
    """Specialized confirmation dialog for application exit."""
    
    def __init__(self, parent=None, collection_in_progress=False):
        if collection_in_progress:
            title = "Exit Confirmation"
            message = "A collection is currently in progress.\nAre you sure you want to exit?"
        else:
            title = "Exit Confirmation"
            message = "Are you sure you want to exit?"
        
        super().__init__(
            parent=parent,
            title=title,
            message=message,
            confirm_text="Yes",
            cancel_text="No",
            default_cancel=True
        )
    
    def keyPressEvent(self, event):
        """Handle key press events for ESC, Y, and N keys."""
        if event.key() == Qt.Key_Escape:
            # ESC key closes the dialog (same as No/Cancel)
            self.cancel_btn.click()
        elif event.key() == Qt.Key_Y:
            # Y key confirms exit (same as Yes)
            self.confirm_btn.click()
        elif event.key() == Qt.Key_N:
            # N key cancels exit (same as No)
            self.cancel_btn.click()
        else:
            super().keyPressEvent(event)


class CancelCollectionDialog(ConfirmationDialog):
    """Specialized confirmation dialog for canceling collection."""
    
    def __init__(self, parent=None):
        super().__init__(
            parent=parent,
            title="Cancel Collection",
            message="Are you sure you want to cancel the current collection?\n\nAny progress will be lost.",
            confirm_text="Cancel Collection",
            cancel_text="Continue Collection",
            default_cancel=True
        )


class DeleteConfirmationDialog(ConfirmationDialog):
    """Specialized confirmation dialog for delete operations."""
    
    def __init__(self, parent=None, item_name="item"):
        super().__init__(
            parent=parent,
            title="Delete Confirmation",
            message=f"Are you sure you want to delete '{item_name}'?\n\nThis action cannot be undone.",
            confirm_text="Delete",
            cancel_text="Cancel",
            default_cancel=True
        )


class OverwriteConfirmationDialog(ConfirmationDialog):
    """Specialized confirmation dialog for file overwrite operations."""
    
    def __init__(self, parent=None, file_path=""):
        message = f"The file already exists:\n{file_path}\n\nDo you want to overwrite it?"
        
        super().__init__(
            parent=parent,
            title="Overwrite File",
            message=message,
            confirm_text="Overwrite",
            cancel_text="Cancel",
            default_cancel=True
        )