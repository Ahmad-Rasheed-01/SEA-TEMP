#!/usr/bin/env python3
"""
Password Status Collector

This module handles collection and parsing of user password status information
using the passwd -S command to gather password change dates, lock status,
and other available password-related information.
"""

import time
from infrastructure.logging import get_logger

logger = get_logger()


def collect_password_status_data(system_utils):
    """
    Collect password status information for all users using passwd -S command.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Dictionary containing password status data for all users
    """
    try:
        logger.info("Collecting password status data for all users")
        
        # First get list of users from /etc/passwd
        passwd_result = system_utils.run_command(["cut", "-d:", "-f1", "/etc/passwd"])
        
        password_status_data = {
            "success": passwd_result.get('success', False),
            "command": "for user in $(cut -d: -f1 /etc/passwd); do passwd -S $user; done",
            "execution_time": 0,
            "return_code": 0
        }
        
        if passwd_result.get('success'):
            users = passwd_result.get('stdout', '').strip().split('\n')
            password_status_data["data"] = _collect_all_users_password_status(system_utils, users)
            
            # Calculate total execution time
            total_time = sum(user_data.get('execution_time', 0) for user_data in password_status_data["data"])
            password_status_data["execution_time"] = total_time
        else:
            password_status_data["error"] = passwd_result.get('stderr', 'Failed to get user list from /etc/passwd')
            password_status_data["data"] = []
            logger.error(f"Failed to get user list: {passwd_result}")
        
        return password_status_data
        
    except Exception as e:
        error_msg = f"Error in password status collection: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "data": [],
            "timestamp": time.time()
        }


def _collect_all_users_password_status(system_utils, users):
    """
    Collect password status for all users.
    
    Args:
        system_utils: SystemUtils instance
        users: List of usernames
        
    Returns:
        list: List of password status information for all users
    """
    password_status_list = []
    
    for username in users:
        if username.strip():  # Skip empty lines
            try:
                logger.debug(f"Collecting password status for user: {username}")
                
                # Run passwd -S for individual user
                passwd_status_result = system_utils.run_command(["passwd", "-S", username.strip()])
                
                user_password_status = {
                    "username": username.strip(),
                    "success": passwd_status_result.get('success', False),
                    "command": f"passwd -S {username.strip()}",
                    "execution_time": passwd_status_result.get('execution_time', 0),
                    "return_code": passwd_status_result.get('return_code', -1),
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                }
                
                if passwd_status_result.get('success'):
                    # Parse the passwd -S output
                    status_info = _parse_passwd_status_output(passwd_status_result.get('stdout', ''), username.strip())
                    user_password_status.update(status_info)
                else:
                    user_password_status["error"] = passwd_status_result.get('stderr', 'Unknown error')
                    user_password_status["status"] = "error"
                    logger.warning(f"Failed to get password status for user {username}: {passwd_status_result.get('stderr', 'Unknown error')}")
                
                password_status_list.append(user_password_status)
                
            except Exception as e:
                error_msg = f"Error collecting password status for user {username}: {str(e)}"
                logger.error(error_msg)
                password_status_list.append({
                    "username": username.strip(),
                    "success": False,
                    "error": error_msg,
                    "status": "error",
                    "timestamp": time.time(),
                    "extractor": "SEA_Users"
                })
    
    return password_status_list


def _parse_passwd_status_output(passwd_output, username):
    """
    Parse passwd -S command output into structured format.
    
    The passwd -S output format is typically:
    username status last_change min_age max_age warn_period inactive_period expire_date
    
    Modern Status codes (as used in Kali Linux and other distributions):
    - P: Account has a usable password
    - PS: Account has a usable password (alternative format)
    - L: Account is locked
    - LK: Account is locked (alternative format)
    - NP: Account has no password
    - NL: Non-login account (no UNIX authentication)
    - !: Account is locked (password starts with !)
    - *: Account is locked or disabled (password starts with *)
    - !!: Password has never been set
    
    Args:
        passwd_output (str): Raw passwd -S command output
        username (str): Username being processed
        
    Returns:
        dict: Structured password status information with actual status codes
    """
    status_info = {
        "rawStatusCode": "unknown",
        "status": "unknown",
        "statusDescription": "Unknown status",
        "lastPasswordChange": None,
        "minimumPasswordAge": None,
        "maximumPasswordAge": None,
        "passwordWarningPeriod": None,
        "passwordInactivityPeriod": None,
        "accountExpirationDate": None
    }
    
    try:
        output_line = passwd_output.strip()
        if not output_line:
            return status_info
        
        # Split the output into fields
        fields = output_line.split()
        
        if len(fields) >= 2:
            # First field should be username, second is status
            if fields[0] == username:
                status_code = fields[1]
                
                # Store the raw status code for reference
                status_info["rawStatusCode"] = status_code
                
                # Parse status code with comprehensive modern support
                if status_code in ['L', 'LK']:
                    status_info["status"] = "locked"
                    status_info["statusDescription"] = f"Account is locked (Status: {status_code})"
                elif status_code == 'NP':
                    status_info["status"] = "no_password"
                    status_info["statusDescription"] = f"Account has no password (Status: {status_code})"
                elif status_code in ['P', 'PS']:
                    status_info["status"] = "password_set"
                    status_info["statusDescription"] = f"Account has a usable password (Status: {status_code})"
                elif status_code == 'NL':
                    status_info["status"] = "non_login"
                    status_info["statusDescription"] = f"Non-login account (Status: {status_code})"
                elif status_code in ['!', '*']:
                    status_info["status"] = "disabled"
                    status_info["statusDescription"] = f"Account is disabled/locked (Status: {status_code})"
                elif status_code == '!!':
                    status_info["status"] = "never_set"
                    status_info["statusDescription"] = f"Password has never been set (Status: {status_code})"
                else:
                    # Handle unknown status codes
                    status_info["status"] = "unknown"
                    status_info["statusDescription"] = f"Unknown status code: {status_code}"
                    logger.warning(f"Unknown password status code '{status_code}' for user {username}")
                
                # Parse additional fields if available
                if len(fields) >= 3 and fields[2] != '':
                    status_info["lastPasswordChange"] = fields[2]
                
                if len(fields) >= 4 and fields[3] != '':
                    status_info["minimumPasswordAge"] = fields[3]
                
                if len(fields) >= 5 and fields[4] != '':
                    status_info["maximumPasswordAge"] = fields[4]
                
                if len(fields) >= 6 and fields[5] != '':
                    status_info["passwordWarningPeriod"] = fields[5]
                
                if len(fields) >= 7 and fields[6] != '':
                    status_info["passwordInactivityPeriod"] = fields[6]
                
                if len(fields) >= 8 and fields[7] != '':
                    status_info["accountExpirationDate"] = fields[7]
            
    except Exception as e:
        logger.error(f"Error parsing passwd status output for {username}: {str(e)}")
        status_info["parseError"] = str(e)
    
    return status_info