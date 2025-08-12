"""Log parsers package for structured log analysis.

This package contains specialized parsers for different types of Linux log files,
each designed to extract structured information from various log sources.
"""

# Import all log parsers
from .syslog_parser import parse_syslog
from .kern_parser import parse_kern_log
from .auth_parser import parse_auth_log
from .dmesg_parser import parse_dmesg
from .boot_parser import parse_boot_log
from .tallylog_parser import parse_tallylog
from .audit_parser import parse_audit_log
from .user_parser import parse_user_log
from .ufw_parser import parse_ufw_log

# Import audit logs collector
from .audits import collect_audit_logs

# Define available parsers and collectors
__all__ = [
    'parse_syslog',
    'parse_kern_log', 
    'parse_auth_log',
    'parse_dmesg',
    'parse_boot_log',
    'parse_tallylog',
    'parse_audit_log',
    'parse_user_log',
    'parse_ufw_log',
    'collect_audit_logs'
]

# Parser mapping for easy access
PARSER_MAP = {
    'syslog': parse_syslog,
    'kern': parse_kern_log,
    'auth': parse_auth_log,
    'dmesg': parse_dmesg,
    'boot': parse_boot_log,
    'tallylog': parse_tallylog,
    'audit': parse_audit_log,
    'user': parse_user_log,
    'ufw': parse_ufw_log
}