"""Navigation button components."""

from PyQt5.QtWidgets import QPushButton
from PyQt5.QtCore import pyqtSignal
from .action_buttons import ActionButton


class NavigationButton(ActionButton):
    """Base class for navigation buttons."""
    
    def __init__(self, text, parent=None):
        super().__init__(text, parent, "primary")


class BackButton(NavigationButton):
    """Standardized back navigation button."""
    
    def __init__(self, text="← Back", parent=None):
        super().__init__(text, parent)
        self.setToolTip("Go back to previous step")


class NextButton(NavigationButton):
    """Standardized next navigation button."""
    
    def __init__(self, text="Next →", parent=None):
        super().__init__(text, parent)
        self.setToolTip("Proceed to next step")