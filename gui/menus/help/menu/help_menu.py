"""Help menu implementation for the SEA application.

This module provides the Help menu implementation for the SEA application.
"""

from PyQt5.QtWidgets import QMenu, QAction
from ..about.about_action import AboutAction
from ..help_content.help_content_action import HelpContentAction


class HelpMenu:
    """Help menu implementation for the SEA application."""
    
    def __init__(self, menu_manager, parent):
        """Initialize the help menu.
        
        Args:
            menu_manager: The menu manager instance.
            parent: The parent window.
        """
        self.menu_manager = menu_manager
        self.parent = parent
        self.menu = None
        self.actions = {}
    
    def create_menu(self):
        """Create the help menu.
        
        Returns:
            The created QMenu object.
        """
        self.menu = self.menu_manager.create_menu("help", "&Help")
        
        # Create about action using the dedicated class
        about_action = AboutAction(self.parent)
        self.actions["about"] = about_action.create_action()
        
        # Create help content action using the dedicated class
        help_content_action = HelpContentAction(self.parent)
        self.actions["help_content"] = help_content_action.create_action()
        
        # Add the actions to the menu
        self.menu.addAction(self.actions["help_content"])
        self.menu.addSeparator()
        self.menu.addAction(self.actions["about"])
        
        return self.menu
    
    def get_menu(self):
        """Get the help menu.
        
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
        # Help menu doesn't have any state-dependent actions
        pass