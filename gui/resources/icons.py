#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Icon collection for SEA (System Evidence Acquisition) application.
This module provides a centralized collection of Unicode emoji icons used throughout the application.
"""

# File and Storage Icons
FOLDER = "📁"
SAVE = "💾"
FILE = "📄"
LOAD = "📂"
EXPORT = "📤"
IMPORT = "📥"
DOCUMENT = "📋"
ARCHIVE = "🗃️"

# System and Process Icons
SYSTEM = "💻"
PROCESS = "⚡"
SERVICE = "🔧"
TASK = "⚙️"
CONFIG = "🔧"
SETTINGS = "⚙️"

# Network Icons
NETWORK = "🌐"
CONNECTION = "🔗"
PORT = "🚪"
SHARE = "🤝"

# Security and User Icons
USER = "👥"
LOGIN = "🔐"
SECURITY = "🔒"
KEY = "🔑"
AUDIT = "📝"

# Status and Action Icons
SUCCESS = "✅"
ERROR = "❌"
WARNING = "⚠️"
INFO = "ℹ️"
SEARCH = "🔍"
REFRESH = "🔄"
START = "🚀"
STOP = "⏹️"
PROGRESS = "⏳"
SPINNER = "🔄"
COPY = "⧉"

# Navigation Icons
EXPAND = "▼"
COLLAPSE = "▶"
UP = "⬆️"
DOWN = "⬇️"
LEFT = "⬅️"
RIGHT = "➡️"

# Data and Analysis Icons
DATA = "📊"
METADATA = "📋"
LOG = "📝"
HASH = "#️⃣"
TIME = "⏰"
DATE = "📅"

# Browser Icons
BROWSER = "🌐"
FIREFOX = "🦊"
CHROME = "🟢"
EDGE = "🔷"
SAFARI = "🧭"

# Icon Categories Dictionary
ICON_CATEGORIES = {
    'file_storage': {
        'folder': FOLDER,
        'save': SAVE,
        'file': FILE,
        'load': LOAD,
        'export': EXPORT,
        'import': IMPORT,
        'document': DOCUMENT,
        'archive': ARCHIVE
    },
    'system': {
        'system': SYSTEM,
        'process': PROCESS,
        'service': SERVICE,
        'task': TASK,
        'config': CONFIG,
        'settings': SETTINGS
    },
    'network': {
        'network': NETWORK,
        'connection': CONNECTION,
        'port': PORT,
        'share': SHARE
    },
    'security': {
        'user': USER,
        'login': LOGIN,
        'security': SECURITY,
        'key': KEY,
        'audit': AUDIT
    },
    'status': {
        'success': SUCCESS,
        'error': ERROR,
        'warning': WARNING,
        'info': INFO,
        'search': SEARCH,
        'refresh': REFRESH,
        'start': START,
        'stop': STOP,
        'progress': PROGRESS,
        'spinner': SPINNER,
        'copy': COPY
    },
    'navigation': {
        'expand': EXPAND,
        'collapse': COLLAPSE,
        'up': UP,
        'down': DOWN,
        'left': LEFT,
        'right': RIGHT
    },
    'data': {
        'data': DATA,
        'metadata': METADATA,
        'log': LOG,
        'hash': HASH,
        'time': TIME,
        'date': DATE
    },
    'browser': {
        'browser': BROWSER,
        'firefox': FIREFOX,
        'chrome': CHROME,
        'edge': EDGE,
        'safari': SAFARI
    }
}

# Collection-specific icon mappings
COLLECTION_ICONS = {
    'users': USER,
    'logins': LOGIN,
    'jobs': TASK,
    'services': SERVICE,
    'processes': PROCESS,
    'network_shares': SHARE,
    'network_ports': PORT,
    'established_connections': CONNECTION,
    'network_caches': NETWORK,
    'file_system': FOLDER,
    'audit_logs': AUDIT,
    'os_settings': SYSTEM,
    'installed_software': SYSTEM,
    'browser': BROWSER,
    'firefox': FIREFOX,
    'firefox_artifacts': NETWORK  # Legacy support
}

class Icons:
    """
    Icon utility class providing easy access to icons and helper methods.
    """
    
    @staticmethod
    def get_category_icons(category: str) -> dict:
        """
        Get all icons for a specific category.
        
        Args:
            category (str): Category name (e.g., 'file_storage', 'system', etc.)
            
        Returns:
            dict: Dictionary of icon names and their Unicode characters
        """
        return ICON_CATEGORIES.get(category, {})
    
    @staticmethod
    def get_collection_icon(collection_type: str) -> str:
        """
        Get the appropriate icon for a data collection type.
        
        Args:
            collection_type (str): Type of data collection
            
        Returns:
            str: Unicode icon character
        """
        return COLLECTION_ICONS.get(collection_type, FILE)
    
    @staticmethod
    def get_status_icon(status: str) -> str:
        """
        Get the appropriate icon for a status message.
        
        Args:
            status (str): Status type ('success', 'error', 'warning', 'info')
            
        Returns:
            str: Unicode icon character
        """
        status_icons = {
            'success': SUCCESS,
            'error': ERROR,
            'warning': WARNING,
            'info': INFO,
            'loading': SPINNER,
            'progress': PROGRESS
        }
        return status_icons.get(status, INFO)
    
    @staticmethod
    def list_all_icons() -> dict:
        """
        Get all available icons organized by category.
        
        Returns:
            dict: Complete icon collection
        """
        return ICON_CATEGORIES

# Usage examples:
# from icons import FOLDER, SUCCESS, Icons
# 
# # Direct usage
# print(f"{FOLDER} My Folder")
# print(f"{SUCCESS} Operation completed")
# 
# # Using the Icons class
# icon = Icons.get_collection_icon('users')
# status_icon = Icons.get_status_icon('success')
# all_file_icons = Icons.get_category_icons('file_storage')