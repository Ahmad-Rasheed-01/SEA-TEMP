"""About action implementation for the SEA application.

This module provides the About action implementation for the SEA application.
"""

from PyQt5.QtWidgets import QAction


class AboutAction:
    """About action implementation for the SEA application."""
    
    def __init__(self, parent):
        """Initialize the about action.
        
        Args:
            parent: The parent window.
        """
        self.parent = parent
        self.action = None
    
    def create_action(self):
        """Create the about action.
        
        Returns:
            The created QAction object.
        """
        self.action = QAction("&About", self.parent)
        self.action.setStatusTip("Show the application's About box")
        self.action.triggered.connect(self.parent.show_about)
        
        return self.action
    
    def get_action(self):
        """Get the about action.
        
        Returns:
            The QAction object.
        """
        return self.action
    
    def update_state(self, collection_running):
        """Update the state of the action based on whether a collection is running.
        
        Args:
            collection_running: Whether a collection is currently running.
        """
        # About action doesn't depend on collection state
        pass