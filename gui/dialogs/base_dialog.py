"""Base dialog class with common functionality."""

from PyQt5.QtWidgets import QMessageBox, QDesktopWidget, QApplication
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from ..styling.theme import StyleManager, Theme


class BaseDialog(QMessageBox):
    """Base class for all application dialogs with consistent behavior."""
    
    def __init__(self, parent=None, title="Dialog", message="", icon=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setText(message)
        
        if icon:
            self.setIcon(icon)
        
        # Clear default buttons to prevent duplicate OK button
        self.setStandardButtons(QMessageBox.NoButton)
        
        self._setup_styling()
        self._center_on_screen()
    
    def _setup_styling(self):
        """Apply consistent styling to the dialog using centralized theme."""
        StyleManager.apply_dialog_style(self)
    
    def _center_on_screen(self):
        """Center the dialog on the screen."""
        # Show the dialog first to get accurate size
        self.show()
        
        # Get screen geometry
        desktop = QDesktopWidget().availableGeometry()
        
        # Calculate center position
        x = (desktop.width() - self.width()) // 2
        y = (desktop.height() - self.height()) // 2
        
        # Move to center
        self.move(x, y)
    
    def show_and_exec(self):
        """Show the dialog and return the result."""
        self._center_on_screen()
        return self.exec_()
    
    def add_styled_button(self, text, role, button_type="default"):
        """Add a button with consistent styling.
        
        Args:
            text: Button text
            role: QMessageBox button role
            button_type: Style type (default, primary, success, danger, warning)
        
        Returns:
            QPushButton: The created button
        """
        button = self.addButton(text, role)
        
        # Apply button styling using centralized theme
        StyleManager.apply_button_style(button, button_type)
        
        return button