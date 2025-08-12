"""Help content action implementation for the SEA application.

This module provides the Help content action implementation for the SEA application.
"""

from PyQt5.QtWidgets import QAction


class HelpContentAction:
    """Help content action implementation for the SEA application."""
    
    def __init__(self, parent):
        """Initialize the help content action.
        
        Args:
            parent: The parent window.
        """
        self.parent = parent
        self.action = None
    
    def create_action(self):
        """Create the help content action.
        
        Returns:
            The created QAction object.
        """
        self.action = QAction("&Help Contents", self.parent)
        self.action.setShortcut("F1")
        self.action.setStatusTip("Show the application's Help contents")
        self.action.triggered.connect(self.parent.show_help)
        
        return self.action
    
    def get_action(self):
        """Get the help content action.
        
        Returns:
            The QAction object.
        """
        return self.action
    
    def update_state(self, collection_running):
        """Update the state of the action based on whether a collection is running.
        
        Args:
            collection_running: Whether a collection is currently running.
        """
        # Help content action doesn't depend on collection state
        pass