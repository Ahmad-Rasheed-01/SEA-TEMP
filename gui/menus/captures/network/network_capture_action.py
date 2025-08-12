"""Network capture action implementation for the SEA application.

This module provides the network capture action implementation for the SEA application.
"""

from PyQt5.QtWidgets import QAction


class NetworkCaptureAction:
    """Network capture action implementation for the SEA application."""
    
    def __init__(self, parent):
        """Initialize the network capture action.
        
        Args:
            parent: The parent window.
        """
        self.parent = parent
        self.action = None
    
    def create_action(self):
        """Create the network capture action.
        
        Returns:
            The created QAction object.
        """
        self.action = QAction("&Network Capture", self.parent)
        self.action.setShortcut("Ctrl+N")
        self.action.setStatusTip("Capture network traffic using tcpdump")
        self.action.triggered.connect(self.parent.open_network_capture)
        
        return self.action
    
    def get_action(self):
        """Get the network capture action.
        
        Returns:
            The QAction object.
        """
        return self.action
    
    def update_state(self, collection_running):
        """Update the state of the action based on whether a collection is running.
        
        Args:
            collection_running: Whether a collection is currently running.
        """
        if self.action:
            self.action.setEnabled(not collection_running)