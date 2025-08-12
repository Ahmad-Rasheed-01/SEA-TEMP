"""Standardized action button components."""

from ...common import QPushButton, pyqtSignal, Qt, QFont
from ...styling.theme import StyleManager


class ActionButton(QPushButton):
    """Base class for standardized action buttons."""
    
    def __init__(self, text, parent=None, button_type="default"):
        super().__init__(text, parent)
        self.button_type = button_type
        self._setup_styling()
    
    def _setup_styling(self):
        """Apply consistent styling based on button type."""
        # Apply styling using centralized theme
        StyleManager.apply_button_style(self, self.button_type)


class StartButton(ActionButton):
    """Standardized start/begin action button."""
    
    def __init__(self, text="Start", parent=None):
        super().__init__(text, parent, "success")
        self.setToolTip("Start the collection process")


class CancelButton(ActionButton):
    """Standardized cancel action button."""
    
    def __init__(self, text="Cancel", parent=None):
        super().__init__(text, parent, "warning")
        self.setToolTip("Cancel the current operation")


class ExitButton(ActionButton):
    """Standardized exit action button."""
    
    def __init__(self, text="Exit", parent=None):
        super().__init__(text, parent, "danger")
        self.setToolTip("Exit the application")


class CloseButton(ActionButton):
    """Standardized close dialog button."""
    
    def __init__(self, text="Close", parent=None):
        super().__init__(text, parent, "default")
        self.setToolTip("Close this dialog")


class OpenFolderButton(ActionButton):
    """Standardized open folder button."""
    
    def __init__(self, text="Open Folder", parent=None):
        super().__init__(text, parent, "primary")
        self.setToolTip("Open the output folder")


class ViewResultsButton(ActionButton):
    """Standardized view results button."""
    
    def __init__(self, text="View Results", parent=None):
        super().__init__(text, parent, "primary")
        self.setToolTip("View the collection results")