"""Audit logs data collection module.

This module handles collection of system audit logs using structured parsers
for different log sources from Kali Linux systems.
"""

import os
# Import log parsers from the same directory
from .syslog_parser import parse_syslog
from .kern_parser import parse_kern_log
from .dmesg_parser import parse_dmesg
from .boot_parser import parse_boot_log
from .auth_parser import parse_auth_log
from .tallylog_parser import parse_tallylog
from .audit_parser import parse_audit_log
from .user_parser import parse_user_log
from .ufw_parser import parse_ufw_log
from infrastructure.logging import get_logger


def collect_audit_logs():
    """
    Collect system audit logs using structured parsers.
    
    Returns:
        dict: Structured audit log data from various sources.
    """
    logger = get_logger()
    audit_data = {
        "collection_info": {
            "description": "Structured audit logs from Kali Linux system",
            "sources": [
                "/var/log/syslog",
                "/var/log/kern.log",
                "/var/log/dmesg",
                "/var/log/boot.log",
                "/var/log/auth.log",
                "/var/log/tallylog",
                "/var/log/audit/audit.log",
                "/var/log/user.log",
                "/var/log/ufw.log"
            ]
        }
    }
    
    # Define log sources and their corresponding parsers
    log_sources = [
        {
            "name": "syslog",
            "path": "/var/log/syslog",
            "parser": parse_syslog,
            "description": "System log messages"
        },
        {
            "name": "kern",
            "path": "/var/log/kern.log",
            "parser": parse_kern_log,
            "description": "Kernel messages"
        },
        {
            "name": "dmesg",
            "path": "/var/log/dmesg",
            "parser": parse_dmesg,
            "description": "Boot-time kernel messages"
        },
        {
            "name": "boot",
            "path": "/var/log/boot.log",
            "parser": parse_boot_log,
            "description": "Boot sequence messages"
        },
        {
            "name": "auth",
            "path": "/var/log/auth.log",
            "parser": parse_auth_log,
            "description": "Authentication and authorization messages"
        },
        {
            "name": "tallylog",
            "path": "/var/log/tallylog",
            "parser": parse_tallylog,
            "description": "Failed login attempts tracking"
        },
        {
            "name": "audit",
            "path": "/var/log/audit/audit.log",
            "parser": parse_audit_log,
            "description": "System audit messages"
        },
        {
            "name": "user",
            "path": "/var/log/user.log",
            "parser": parse_user_log,
            "description": "User-level messages"
        },
        {
            "name": "ufw",
            "path": "/var/log/ufw.log",
            "parser": parse_ufw_log,
            "description": "Uncomplicated Firewall messages"
        }
    ]
    
    # Process each log source
    for log_source in log_sources:
        log_name = log_source['name']
        try:
            logger.info(f"Processing {log_name} from {log_source['path']}")
            
            if os.path.exists(log_source['path']):
                parsed_data = log_source['parser'](log_source['path'])
                audit_data[log_name] = parsed_data
                logger.info(f"Successfully parsed {log_name}")
            else:
                audit_data[log_name] = {
                    "status": "file_not_found",
                    "path": log_source['path'],
                    "entries": []
                }
                logger.warning(f"Log file not found: {log_source['path']}")
                
        except Exception as e:
            error_msg = f"Error processing {log_name}: {str(e)}"
            logger.error(error_msg)
            audit_data[log_name] = {
                "status": "error",
                "error": error_msg,
                "entries": []
            }
    
    return audit_data