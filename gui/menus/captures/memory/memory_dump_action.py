"""Memory dump action implementation for the SEA application.

This module provides the memory dump action implementation for the SEA application.
"""

from PyQt5.QtWidgets import QAction


class MemoryDumpAction:
    """Memory dump action implementation for the SEA application."""
    
    def __init__(self, parent):
        """Initialize the memory dump action.
        
        Args:
            parent: The parent window.
        """
        self.parent = parent
        self.action = None
    
    def create_action(self):
        """Create the memory dump action.
        
        Returns:
            The created QAction object.
        """
        self.action = QAction("&Memory Dump", self.parent)
        self.action.setShortcut("Ctrl+M")
        self.action.setStatusTip("Capture memory dump using AVML")
        self.action.triggered.connect(self.parent.open_memory_dump)
        
        return self.action
    
    def get_action(self):
        """Get the memory dump action.
        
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