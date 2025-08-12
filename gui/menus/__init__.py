"""Menu system for the SEA application.

This package contains the menu system components for the SEA application,
including menu bars, menus, and actions.
"""

from PyQt5.QtWidgets import QMenuBar, QMenu, QAction
from .menu_manager import MenuManager

# Import menu modules for direct access
from .file import FileMenu
from .captures import CapturesMenu
from .help import HelpMenu

# Import specific actions for direct access
from .captures.network import NetworkCaptureAction
from .captures.memory import MemoryDumpAction
from .help.about import AboutAction
from .help.help_content import HelpContentAction