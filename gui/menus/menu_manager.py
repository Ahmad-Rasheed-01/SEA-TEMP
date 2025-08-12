"""Menu manager for the SEA application.

This module provides a centralized manager for creating and managing menus
in the SEA application.
"""

from PyQt5.QtWidgets import QMenuBar, QMenu, QAction
from PyQt5.QtCore import Qt

# Import menu modules
from .file import FileMenu
from .captures import CapturesMenu
from .help import HelpMenu


class MenuManager:
    """Manager for creating and managing menus in the SEA application."""
    
    def __init__(self, parent):
        """Initialize the menu manager.
        
        Args:
            parent: The parent window that will contain the menu bar.
        """
        self.parent = parent
        self.menu_bar = QMenuBar(parent)
        self.menus = {}
        self.actions = {}
        
        # Set the menu bar on the parent window
        parent.setMenuBar(self.menu_bar)
    
    def create_menu(self, name, title):
        """Create a new menu and add it to the menu bar.
        
        Args:
            name: Internal name for the menu (used as a key).
            title: Display title for the menu.
            
        Returns:
            The created QMenu object.
        """
        menu = self.menu_bar.addMenu(title)
        self.menus[name] = menu
        return menu
    
    def get_menu(self, name):
        """Get a menu by its internal name.
        
        Args:
            name: Internal name of the menu.
            
        Returns:
            The QMenu object, or None if not found.
        """
        return self.menus.get(name)
    
    def add_action(self, menu_name, action_name, title, callback=None, shortcut=None, 
                   status_tip=None, enabled=True, checkable=False, checked=False):
        """Add an action to a menu.
        
        Args:
            menu_name: Internal name of the menu to add the action to.
            action_name: Internal name for the action (used as a key).
            title: Display title for the action.
            callback: Function to call when the action is triggered.
            shortcut: Keyboard shortcut for the action.
            status_tip: Status tip to display in the status bar.
            enabled: Whether the action is initially enabled.
            checkable: Whether the action can be checked/unchecked.
            checked: Initial checked state (if checkable is True).
            
        Returns:
            The created QAction object, or None if the menu was not found.
        """
        menu = self.get_menu(menu_name)
        if not menu:
            return None
        
        action = QAction(title, self.parent)
        
        if shortcut:
            action.setShortcut(shortcut)
        
        if status_tip:
            action.setStatusTip(status_tip)
        
        action.setEnabled(enabled)
        
        if checkable:
            action.setCheckable(True)
            action.setChecked(checked)
        
        if callback:
            action.triggered.connect(callback)
        
        menu.addAction(action)
        self.actions[action_name] = action
        
        return action
    
    def add_separator(self, menu_name):
        """Add a separator to a menu.
        
        Args:
            menu_name: Internal name of the menu to add the separator to.
            
        Returns:
            True if the separator was added, False if the menu was not found.
        """
        menu = self.get_menu(menu_name)
        if not menu:
            return False
        
        menu.addSeparator()
        return True
    
    def get_action(self, action_name):
        """Get an action by its internal name.
        
        Args:
            action_name: Internal name of the action.
            
        Returns:
            The QAction object, or None if not found.
        """
        return self.actions.get(action_name)
    
    def enable_action(self, action_name, enabled=True):
        """Enable or disable an action.
        
        Args:
            action_name: Internal name of the action.
            enabled: Whether to enable or disable the action.
            
        Returns:
            True if the action was found and its state was changed,
            False otherwise.
        """
        action = self.get_action(action_name)
        if not action:
            return False
        
        action.setEnabled(enabled)
        return True
    
    def setup_standard_menus(self):
        """Set up the standard menus for the SEA application.
        
        This creates the File, Captures, and Help menus with standard actions.
        
        Returns:
            A dictionary of the created menus.
        """
        # Create menu instances
        self.file_menu = FileMenu(self, self.parent)
        self.captures_menu = CapturesMenu(self, self.parent)
        self.help_menu = HelpMenu(self, self.parent)
        
        # Create menus
        self.file_menu.create_menu()
        self.captures_menu.create_menu()
        self.help_menu.create_menu()
        
        return self.menus
    
    def update_menu_state(self, collection_running):
        """Update the state of menu items based on whether a collection is running.
        
        Args:
            collection_running: Whether a collection is currently running.
            
        Returns:
            None
        """
        # Update menu states
        if hasattr(self, 'file_menu'):
            self.file_menu.update_state(collection_running)
        
        if hasattr(self, 'captures_menu'):
            self.captures_menu.update_state(collection_running)
        
        if hasattr(self, 'help_menu'):
            self.help_menu.update_state(collection_running)