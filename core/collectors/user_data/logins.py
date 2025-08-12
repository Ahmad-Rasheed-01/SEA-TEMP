"""Login history data collection module.

This module collects comprehensive login information including:
- Basic login history (last, who commands)
- Binary login logs (wtmp, btmp, lastlog, faillog, faillock, utmp)
- Failed login attempts and authentication data
"""

import os
from infrastructure.general.system_utils import SystemUtils
from ..filesystem.login_logs import collect_all_login_logs


def collect_logins():
    """
    Collect comprehensive login history information.
    
    Returns:
        dict: Complete login data with separate subsections for each type
    """
    login_data = {}
    system_utils = SystemUtils()
    
    try:
        # Collect binary login logs data
        binary_login_logs = collect_all_login_logs()
        
        # WTMP logs subsection
        if "wtmpLogs" in binary_login_logs:
            login_data["wtmp_logs"] = {
                "logs": binary_login_logs["wtmpLogs"],
                "command_output": binary_login_logs.get("lastCommandOutput", {})
            }
        
        # BTMP logs subsection (failed logins)
        if "btmpLogs" in binary_login_logs:
            login_data["btmp_logs"] = {
                "logs": binary_login_logs["btmpLogs"],
                "command_output": binary_login_logs.get("lastbCommandOutput", {})
            }
        
        # LASTLOG logs subsection
        if "lastlogLogs" in binary_login_logs:
            login_data["lastlog_logs"] = {
                "logs": binary_login_logs["lastlogLogs"],
                "command_output": binary_login_logs.get("lastlogCommandOutput", {})
            }
        
        # FAILLOG logs subsection
        if "faillogLogs" in binary_login_logs:
            login_data["faillog_logs"] = {
                "logs": binary_login_logs["faillogLogs"],
                "command_output": binary_login_logs.get("faillogCommandOutput", {})
            }
        
        # FAILLOCK logs subsection
        if "faillockLogs" in binary_login_logs:
            login_data["faillock_logs"] = {
                "logs": binary_login_logs["faillockLogs"],
                "command_output": binary_login_logs.get("faillockCommandOutput", {})
            }
        

        
    except Exception as e:
        login_data["error"] = str(e)
    
    return login_data