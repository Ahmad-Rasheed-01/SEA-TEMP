"""File menu implementation for the SEA application.

This module provides the File menu implementation for the SEA application.
"""

from PyQt5.QtWidgets import QMenu, QAction


class FileMenu:
    """File menu implementation for the SEA application."""
    
    def __init__(self, menu_manager, parent):
        """Initialize the file menu.
        
        Args:
            menu_manager: The menu manager instance.
            parent: The parent window.
        """
        self.menu_manager = menu_manager
        self.parent = parent
        self.menu = None
        self.actions = {}
    
    def create_menu(self):
        """Create the file menu.
        
        Returns:
            The created QMenu object.
        """
        self.menu = self.menu_manager.create_menu("file", "&File")
        
        # Add load collection action
        self.actions["load_collection"] = self.menu_manager.add_action(
            "file", "load_collection", "&Load Collection...", 
            callback=self._load_collection,
            shortcut="Ctrl+O",
            status_tip="Load collection from a directory"
        )
        
        # Add separator
        self.menu_manager.add_separator("file")
        
        # Add exit action
        self.actions["exit"] = self.menu_manager.add_action(
            "file", "exit", "E&xit", 
            callback=self.parent.close,
            shortcut="Ctrl+Q",
            status_tip="Exit the application"
        )
        
        return self.menu
    
    def get_menu(self):
        """Get the file menu.
        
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
        # Disable load collection during collection
        if "load_collection" in self.actions:
            self.actions["load_collection"].setEnabled(not collection_running)
    
    def _load_collection(self):
        """Handle load collection action."""
        # Delegate to the main window's content area to load collection
        if hasattr(self.parent, 'content_area'):
            self.parent.content_area.load_results(None)  # None triggers file dialog