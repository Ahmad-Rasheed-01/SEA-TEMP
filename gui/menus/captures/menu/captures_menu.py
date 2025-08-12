"""Captures menu implementation for the SEA application.

This module provides the Captures menu implementation for the SEA application.
"""

from PyQt5.QtWidgets import QMenu, QAction
from ..network.network_capture_action import NetworkCaptureAction
from ..memory.memory_dump_action import MemoryDumpAction


class CapturesMenu:
    """Captures menu implementation for the SEA application."""
    
    def __init__(self, menu_manager, parent):
        """Initialize the captures menu.
        
        Args:
            menu_manager: The menu manager instance.
            parent: The parent window.
        """
        self.menu_manager = menu_manager
        self.parent = parent
        self.menu = None
        self.actions = {}
    
    def create_menu(self):
        """Create the captures menu.
        
        Returns:
            The created QMenu object.
        """
        self.menu = self.menu_manager.create_menu("captures", "&Captures")
        
        # Create network capture action using the dedicated class
        network_capture = NetworkCaptureAction(self.parent)
        self.actions["network_capture"] = network_capture.create_action()
        
        # Create memory dump action using the dedicated class
        memory_dump = MemoryDumpAction(self.parent)
        self.actions["memory_dump"] = memory_dump.create_action()
        
        # Add the actions to the menu
        self.menu.addAction(self.actions["network_capture"])
        self.menu.addAction(self.actions["memory_dump"])
        
        return self.menu
    
    def get_menu(self):
        """Get the captures menu.
        
        Returns:
            The QMenu object.
        """
        return self.menu
    
    def get_action(self, action_name):
        """Get an action by its name.
        
        Args:
            action_name: The name of the action.
            
        Returns:
            The QAction object, or None if not found.
        """
        return self.actions.get(action_name)
    
    def update_state(self, collection_running):
        """Update the state of menu items based on whether a collection is running.
        
        Args:
            collection_running: Whether a collection is currently running.
        """
        # Disable network capture when a collection is running
        network_capture_action = self.get_action("network_capture")
        if network_capture_action:
            network_capture_action.setEnabled(not collection_running)
            
        # Disable memory dump when a collection is running
        memory_dump_action = self.get_action("memory_dump")
        if memory_dump_action:
            memory_dump_action.setEnabled(not collection_running)