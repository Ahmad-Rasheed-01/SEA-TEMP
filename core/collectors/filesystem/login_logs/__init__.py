"""Login logs collection package.

This package provides specialized collection and parsing of binary login log files
including wtmp, btmp, lastlog, faillog, faillock, and utmp files.
"""

# Import parse functions (new structured approach)
from .wtmp_parser import parse_wtmp
from .btmp_parser import parse_btmp
from .lastlog_parser import parse_lastlog
from .faillog_parser import parse_faillog
from .faillock_parser import parse_faillock
from .utmp_parser import parse_utmp

# Import collect functions (legacy compatibility)
from .wtmp_parser import collect_wtmp_logs
from .btmp_parser import collect_btmp_logs
from .lastlog_parser import collect_lastlog_logs
from .faillog_parser import collect_faillog_logs
from .faillock_parser import collect_faillock_logs
from .utmp_parser import collect_utmp_logs

# Define available parsers and collectors
__all__ = [
    # Parse functions (structured approach)
    'parse_wtmp',
    'parse_btmp', 
    'parse_lastlog',
    'parse_faillog',
    'parse_faillock',
    'parse_utmp',
    # Collect functions (legacy compatibility)
    'collect_wtmp_logs',
    'collect_btmp_logs',
    'collect_lastlog_logs',
    'collect_faillog_logs',
    'collect_faillock_logs',
    'collect_utmp_logs',
    'collect_all_login_logs'
]

# Parser mapping for easy access (similar to log_parsers)
PARSER_MAP = {
    'wtmp': parse_wtmp,
    'btmp': parse_btmp,
    'lastlog': parse_lastlog,
    'faillog': parse_faillog,
    'faillock': parse_faillock,
    'utmp': parse_utmp
}

def collect_all_login_logs():
    """
    Collect all login log files.
    
    Returns:
        dict: Combined login log data from all sources
    """
    login_logs_data = {
        "collectionInfo": {
            "type": "login_logs",
            "extractor": "SEA_LoginLogs"
        }
    }
    
    # Collect from each binary log file type
    login_logs_data.update(collect_wtmp_logs())
    login_logs_data.update(collect_btmp_logs())
    login_logs_data.update(collect_lastlog_logs())
    login_logs_data.update(collect_faillog_logs())
    login_logs_data.update(collect_faillock_logs())
    login_logs_data.update(collect_utmp_logs())
    
    return login_logs_data