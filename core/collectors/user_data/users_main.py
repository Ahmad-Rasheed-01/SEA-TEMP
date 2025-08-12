#!/usr/bin/env python3
"""
User Data Collector

This module collects comprehensive user account information from the system,
including user accounts, groups, login history, authentication logs, and
user-specific configuration files.
"""

import os
import time
import json
from pathlib import Path
from infrastructure.general.system_utils import SystemUtils
from infrastructure.logging import get_logger
from .user_collectors import (
    collect_passwd_data,
    collect_shadow_data,
    collect_group_data,
    collect_home_directories_data,
    collect_sudo_config_data,
    collect_password_status_data
)

logger = get_logger()


def collect_users():
    """
    Collect comprehensive system user information.
    
    Returns:
        dict: Dictionary containing detailed user data
    """
    system_utils = SystemUtils()
    users_data = {}
    
    try:
        logger.info("Starting user data collection")
        
        # Collect passwd file data using modular collector
        users_data["userAccounts"] = collect_passwd_data(system_utils)
        
        # Collect shadow file data using modular collector
        users_data["passwordInfo"] = collect_shadow_data(system_utils)
        
        # Collect password status data using modular collector
        users_data["passwordStatus"] = collect_password_status_data(system_utils)
        
        # Collect group file data using modular collector
        users_data["groupAccounts"] = collect_group_data(system_utils)
        
        # Collect home directories data using modular collector
        home_dirs_data = collect_home_directories_data(system_utils)
        users_data.update(home_dirs_data)
        
        # Collect sudo configuration data using modular collector
        sudo_config_data = collect_sudo_config_data(system_utils)
        users_data.update(sudo_config_data)
        
        logger.info("User data collection completed successfully")
        
    except Exception as e:
        error_msg = f"Error in user data collection: {str(e)}"
        users_data["collectionError"] = {
            "error": error_msg,
            "timestamp": time.time()
        }
        logger.error(error_msg)
    
    return users_data


# All parsing functions have been moved to separate modules in the users/ directory
# This file now serves as the main orchestrator for user data collection