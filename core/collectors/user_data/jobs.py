"""Scheduled jobs data collection module.

This module collects information about scheduled jobs including
crontabs, anacron jobs, and at jobs with structured parsing.
"""

import re
import os
import time
from infrastructure.general.system_utils import SystemUtils
from infrastructure.utils.general import run_command
from infrastructure.general.time_utils import TimeUtils


def interpret_cron_schedule(schedule_parts):
    """
    Interpret cron schedule format into human-readable description.
    """
    if isinstance(schedule_parts, dict) and 'special' in schedule_parts:
        special_meanings = {
            '@yearly': 'Once a year (January 1st at midnight)',
            '@annually': 'Once a year (January 1st at midnight)',
            '@monthly': 'Once a month (1st day at midnight)',
            '@weekly': 'Once a week (Sunday at midnight)',
            '@daily': 'Once a day (at midnight)',
            '@midnight': 'Once a day (at midnight)',
            '@hourly': 'Once an hour (at minute 0)',
            '@reboot': 'At system startup/reboot'
        }
        return special_meanings.get(schedule_parts['special'], schedule_parts['special'])
    
    if isinstance(schedule_parts, dict):
        minute = schedule_parts.get('minute', '*')
        hour = schedule_parts.get('hour', '*')
        day = schedule_parts.get('day', '*')
        month = schedule_parts.get('month', '*')
        weekday = schedule_parts.get('weekday', '*')
        
        # Build human-readable description
        description_parts = []
        
        # Minute interpretation
        if minute == '*':
            description_parts.append('every minute')
        elif minute.isdigit():
            description_parts.append(f'at minute {minute}')
        elif '/' in minute:
            base, interval = minute.split('/')
            if base == '*':
                description_parts.append(f'every {interval} minutes')
            else:
                description_parts.append(f'every {interval} minutes starting from minute {base}')
        else:
            description_parts.append(f'at minute(s) {minute}')
        
        # Hour interpretation
        if hour == '*':
            if minute != '*':
                description_parts.append('of every hour')
        elif hour.isdigit():
            description_parts.append(f'at {hour}:00')
        elif '/' in hour:
            base, interval = hour.split('/')
            if base == '*':
                description_parts.append(f'every {interval} hours')
            else:
                description_parts.append(f'every {interval} hours starting from {base}:00')
        else:
            description_parts.append(f'at hour(s) {hour}')
        
        # Day interpretation
        if day != '*':
            if day.isdigit():
                description_parts.append(f'on day {day} of the month')
            else:
                description_parts.append(f'on day(s) {day} of the month')
        
        # Month interpretation
        if month != '*':
            month_names = {
                '1': 'January', '2': 'February', '3': 'March', '4': 'April',
                '5': 'May', '6': 'June', '7': 'July', '8': 'August',
                '9': 'September', '10': 'October', '11': 'November', '12': 'December'
            }
            if month.isdigit() and month in month_names:
                description_parts.append(f'in {month_names[month]}')
            else:
                description_parts.append(f'in month(s) {month}')
        
        # Weekday interpretation
        if weekday != '*':
            weekday_names = {
                '0': 'Sunday', '1': 'Monday', '2': 'Tuesday', '3': 'Wednesday',
                '4': 'Thursday', '5': 'Friday', '6': 'Saturday', '7': 'Sunday'
            }
            if weekday.isdigit() and weekday in weekday_names:
                description_parts.append(f'on {weekday_names[weekday]}')
            else:
                description_parts.append(f'on weekday(s) {weekday}')
        
        return ' '.join(description_parts).capitalize()
    
    return 'Unknown schedule format'

def parse_cron_line(line, source_file="unknown"):
    """
    Parse a single cron line into structured format with active/inactive status and detailed schedule interpretation.
    
    Args:
        line (str): Cron line to parse
        source_file (str): Source file path
        
    Returns:
        dict: Parsed cron entry or None if invalid
    """
    collection_timestamp = TimeUtils.get_unix_timestamp()
    
    original_line = line
    line = line.strip()
    
    # Handle empty lines
    if not line:
        return None
    
    # Check for commented/inactive jobs (lines starting with #)
    is_inactive = line.startswith('#')
    if is_inactive:
        # Remove the # and any following whitespace to parse the job
        line = line[1:].strip()
        # If after removing #, line is empty or just a comment, skip
        if not line or not any(c.isalnum() for c in line):
            return {
                'type': 'comment',
                'content': original_line,
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'comment_only',
                'collector': 'jobs',
                'timestamp': collection_timestamp
            }
    
    # Skip pure comment lines that don't contain job patterns
    if not is_inactive and line.startswith('#'):
        return {
                'type': 'comment',
                'content': original_line,
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'comment_only',
                'collector': 'jobs',
                'timestamp': collection_timestamp
            }
    
    # Handle environment variable assignments (KEY=VALUE)
    if '=' in line and not line.startswith('@'):
        parts = line.split('=', 1)
        if len(parts) == 2 and ' ' not in parts[0]:
            return {
                'type': 'environment',
                'variable': parts[0],
                'value': parts[1],
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'inactive' if is_inactive else 'active',
                'collector': 'jobs',
                'timestamp': collection_timestamp,
                'description': f'Environment variable {parts[0]} set to {parts[1]}'
            }
    
    # Handle special time strings (@reboot, @daily, etc.)
    if line.startswith('@'):
        parts = line.split(None, 2)
        if len(parts) >= 2:
            parsed_schedule = {'special': parts[0]}
            schedule_description = interpret_cron_schedule(parsed_schedule)
            
            return {
                'type': 'cron_job',
                'schedule': parts[0],
                'user': parts[1] if len(parts) > 2 else 'root',
                'command': parts[2] if len(parts) > 2 else parts[1],
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'inactive' if is_inactive else 'active',
                'collector': 'jobs',
                'timestamp': collection_timestamp,
                'parsed_schedule': parsed_schedule,
                'schedule_description': schedule_description,
                'action': parts[2] if len(parts) > 2 else parts[1],
                'command_details': {
                    'full_command': parts[2] if len(parts) > 2 else parts[1],
                    'executable': (parts[2] if len(parts) > 2 else parts[1]).split()[0] if (parts[2] if len(parts) > 2 else parts[1]) else '',
                    'arguments': ' '.join((parts[2] if len(parts) > 2 else parts[1]).split()[1:]) if len((parts[2] if len(parts) > 2 else parts[1]).split()) > 1 else ''
                }
            }
    
    # Handle standard cron format: minute hour day month weekday [user] command
    parts = line.split(None, 6)
    if len(parts) >= 6:
        # Determine if user field is present (system crontab vs user crontab)
        has_user_field = source_file in ['/etc/crontab'] or '/etc/cron.d/' in source_file
        
        if has_user_field and len(parts) >= 6:
            parsed_schedule = {
                'minute': parts[0],
                'hour': parts[1],
                'day': parts[2],
                'month': parts[3],
                'weekday': parts[4]
            }
            schedule_description = interpret_cron_schedule(parsed_schedule)
            command = parts[6] if len(parts) > 6 else ''
            
            return {
                'type': 'cron_job',
                'schedule': f"{parts[0]} {parts[1]} {parts[2]} {parts[3]} {parts[4]}",
                'user': parts[5],
                'command': command,
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'inactive' if is_inactive else 'active',
                'collector': 'jobs',
                'timestamp': collection_timestamp,
                'parsed_schedule': parsed_schedule,
                'schedule_description': schedule_description,
                'action': command,
                'command_details': {
                    'full_command': command,
                    'executable': command.split()[0] if command else '',
                    'arguments': ' '.join(command.split()[1:]) if len(command.split()) > 1 else ''
                }
            }
        elif not has_user_field and len(parts) >= 5:
            parsed_schedule = {
                'minute': parts[0],
                'hour': parts[1],
                'day': parts[2],
                'month': parts[3],
                'weekday': parts[4]
            }
            schedule_description = interpret_cron_schedule(parsed_schedule)
            command = ' '.join(parts[5:])
            
            return {
                'type': 'cron_job',
                'schedule': f"{parts[0]} {parts[1]} {parts[2]} {parts[3]} {parts[4]}",
                'user': 'current_user',
                'command': command,
                'source_file': source_file,
                'raw_line': original_line,
                'status': 'inactive' if is_inactive else 'active',
                'collector': 'jobs',
                'timestamp': collection_timestamp,
                'parsed_schedule': parsed_schedule,
                'schedule_description': schedule_description,
                'action': command,
                'command_details': {
                    'full_command': command,
                    'executable': command.split()[0] if command else '',
                    'arguments': ' '.join(command.split()[1:]) if len(command.split()) > 1 else ''
                }
            }
    
    # If we can't parse it, return as unparsed
    return {
        'type': 'unparsed',
        'content': line,
        'source_file': source_file,
        'raw_line': original_line,
        'status': 'inactive' if is_inactive else 'unknown',
        'collector': 'jobs',
        'timestamp': collection_timestamp
    }


def parse_cron_content(content, source_file="unknown"):
    """
    Parse cron file content into structured format.
    
    Args:
        content (str): Raw cron file content
        source_file (str): Source file path
        
    Returns:
        list: List of parsed cron entries
    """
    if not content:
        return []
    
    entries = []
    lines = content.split('\n')
    
    for line_num, line in enumerate(lines, 1):
        parsed = parse_cron_line(line, source_file)
        if parsed:
            parsed['line_number'] = line_num
            entries.append(parsed)
    
    return entries


def collect_user_crontabs_from_passwd():
    """
    Collect user crontabs by enumerating ALL users from passwd file and using crontab command.
    
    Returns:
        dict: Dictionary of user crontabs with parsed entries for ALL users
    """
    import time
    system_utils = SystemUtils()
    user_crontabs = {}
    
    try:
        # Get all users from passwd file
        passwd_result = system_utils.run_command(['cat', '/etc/passwd'])
        if not passwd_result['success']:
            return {'error': 'Could not read /etc/passwd file'}
        
        # Parse passwd file to get ALL usernames (no filtering)
        users = []
        for line in passwd_result['stdout'].split('\n'):
            if line.strip() and not line.startswith('#'):
                parts = line.split(':')
                if len(parts) >= 1:
                    username = parts[0]
                    # Include ALL users regardless of UID or shell
                    users.append(username)
        
        # Collect crontab for each user (ALL users)
        for username in users:
            try:
                # Try to get user's crontab using crontab -u username -l
                crontab_result = system_utils.run_command(['crontab', '-u', username, '-l'])
                
                # Base user data structure with metadata
                user_data = {
                    'success': False,
                    'command': ['crontab', '-u', username, '-l'],
                    'execution_time': crontab_result.get('execution_time', 0),
                    'return_code': crontab_result.get('return_code', -1),
                    'timestamp': time.time(),
                    'extractor': 'SEA_Jobs'
                }
                
                if crontab_result['success'] and crontab_result['stdout'].strip():
                    # Parse the crontab content
                    parsed_entries = parse_cron_content(crontab_result['stdout'], f'/var/spool/cron/crontabs/{username}')
                    
                    user_data.update({
                        'success': True,
                        'method': 'crontab_command',
                        'raw_content': crontab_result['stdout'],
                        'parsed_entries': parsed_entries,
                        'entry_count': len([e for e in parsed_entries if e['type'] == 'cron_job']),
                        'active_jobs': len([e for e in parsed_entries if e['type'] == 'cron_job' and e.get('status') == 'active']),
                        'inactive_jobs': len([e for e in parsed_entries if e['type'] == 'cron_job' and e.get('status') == 'inactive'])
                    })
                elif 'no crontab for' in crontab_result.get('stderr', '').lower():
                    user_data.update({
                        'success': True,
                        'method': 'crontab_command',
                        'status': 'no_crontab',
                        'message': f'No crontab for user {username}',
                        'parsed_entries': [],
                        'entry_count': 0,
                        'active_jobs': 0,
                        'inactive_jobs': 0
                    })
                else:
                    # Try alternative method: check /var/spool/cron/crontabs directly
                    spool_file = f'/var/spool/cron/crontabs/{username}'
                    spool_result = system_utils.run_command(['cat', spool_file])
                    
                    if spool_result['success']:
                        parsed_entries = parse_cron_content(spool_result['stdout'], spool_file)
                        user_data.update({
                            'success': True,
                            'method': 'direct_file_access',
                            'file_path': spool_file,
                            'raw_content': spool_result['stdout'],
                            'parsed_entries': parsed_entries,
                            'entry_count': len([e for e in parsed_entries if e['type'] == 'cron_job']),
                            'active_jobs': len([e for e in parsed_entries if e['type'] == 'cron_job' and e.get('status') == 'active']),
                            'inactive_jobs': len([e for e in parsed_entries if e['type'] == 'cron_job' and e.get('status') == 'inactive'])
                        })
                    else:
                        user_data.update({
                            'success': False,
                            'method': 'both_failed',
                            'crontab_error': crontab_result.get('stderr', 'Unknown error'),
                            'file_error': spool_result.get('error', 'Could not access spool file'),
                            'parsed_entries': [],
                            'entry_count': 0,
                            'active_jobs': 0,
                            'inactive_jobs': 0
                        })
                
                user_crontabs[username] = user_data
            
            except Exception as e:
                user_crontabs[username] = {
                    'success': False,
                    'command': ['crontab', '-u', username, '-l'],
                    'execution_time': 0,
                    'return_code': -1,
                    'timestamp': time.time(),
                    'extractor': 'SEA_Jobs',
                    'error': f'Exception while collecting crontab: {str(e)}',
                    'parsed_entries': [],
                    'entry_count': 0,
                    'active_jobs': 0,
                    'inactive_jobs': 0
                }
    
    except Exception as e:
        return {'error': f'Failed to enumerate users: {str(e)}'}
    
    return user_crontabs


def collect_cron_directories():
    """
    Collect all cron-related directories and files.
    
    Returns:
        dict: Dictionary of cron directories and their contents
    """
    system_utils = SystemUtils()
    cron_data = {}
    
    # Define cron directories to check
    cron_dirs = [
        '/etc/cron.d',
        '/etc/cron.daily',
        '/etc/cron.hourly',
        '/etc/cron.weekly',
        '/etc/cron.monthly'
    ]
    
    for cron_dir in cron_dirs:
        dir_name = os.path.basename(cron_dir)
        cron_data[dir_name] = {
            'path': cron_dir,
            'files': [],
            'scripts': []
        }
        
        # List files in directory
        ls_result = system_utils.run_command(['ls', '-la', cron_dir])
        if ls_result['success']:
            cron_data[dir_name]['directory_listing'] = ls_result['stdout']
            
            # Get individual files
            find_result = system_utils.run_command(['find', cron_dir, '-type', 'f'])
            if find_result['success']:
                files = [f.strip() for f in find_result['stdout'].split('\n') if f.strip()]
                
                for file_path in files:
                    file_info = {
                        'path': file_path,
                        'name': os.path.basename(file_path)
                    }
                    
                    # Get file metadata
                    stat_result = system_utils.run_command(['stat', file_path])
                    if stat_result['success']:
                        file_info['metadata'] = stat_result['stdout']
                    
                    # For cron.d files, parse content as cron entries
                    if dir_name == 'cron.d':
                        cat_result = system_utils.run_command(['cat', file_path])
                        if cat_result['success']:
                            file_info['content'] = cat_result['stdout']
                            parsed_entries = parse_cron_content(cat_result['stdout'], file_path)
                            
                            # Add timestamp and collector info to each entry
                            collection_timestamp = TimeUtils.get_unix_timestamp()
                            for entry in parsed_entries:
                                if entry:
                                    entry['timestamp'] = collection_timestamp
                                    entry['collector'] = 'jobs'
                            
                            file_info['parsed_entries'] = parsed_entries
                        cron_data[dir_name]['files'].append(file_info)
                    else:
                        # For other cron directories, these are typically scripts
                        # Get basic info about the script
                        file_result = system_utils.run_command(['file', file_path])
                        if file_result['success']:
                            file_info['file_type'] = file_result['stdout']
                        
                        # Check if executable
                        test_result = system_utils.run_command(['test', '-x', file_path])
                        file_info['executable'] = test_result['success']
                        
                        cron_data[dir_name]['scripts'].append(file_info)
        else:
            cron_data[dir_name]['error'] = ls_result.get('error', 'Directory not accessible')
    
    return cron_data


def parse_anacron_content(content):
    """
    Parse anacron configuration content.
    
    Args:
        content (str): Raw anacron file content
        
    Returns:
        list: Parsed anacron entries
    """
    entries = []
    if not content:
        return entries
    
    lines = content.strip().split('\n')
    
    for line_num, line in enumerate(lines, 1):
        line = line.strip()
        
        if not line or line.startswith('#'):
            if line.startswith('#'):
                entries.append({
                    'type': 'comment',
                    'line_number': line_num,
                    'content': line,
                    'original_line': line
                })
            continue
        
        # Anacron format: period delay job-identifier command
        parts = line.split(None, 3)
        if len(parts) >= 4:
            entries.append({
                'type': 'anacron_job',
                'line_number': line_num,
                'period': parts[0],
                'delay': parts[1],
                'job_identifier': parts[2],
                'command': parts[3],
                'original_line': line,
                'status': 'active'
            })
        elif '=' in line:
            # Environment variable
            key, value = line.split('=', 1)
            entries.append({
                'type': 'environment',
                'line_number': line_num,
                'variable': key.strip(),
                'value': value.strip(),
                'original_line': line
            })
        else:
            entries.append({
                'type': 'unknown',
                'line_number': line_num,
                'content': line,
                'original_line': line
            })
    
    return entries


def parse_at_queue(content):
    """
    Parse at queue output.
    
    Args:
        content (str): Raw atq command output
        
    Returns:
        list: Parsed at job entries
    """
    jobs = []
    if not content:
        return jobs
    
    lines = content.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # atq output format: job_number date time queue user
        parts = line.split()
        if len(parts) >= 5:
            jobs.append({
                'job_number': parts[0],
                'date': parts[1],
                'time': parts[2],
                'queue': parts[3],
                'user': parts[4],
                'full_line': line
            })
        else:
            jobs.append({
                'unparsed_line': line
            })
    
    return jobs


def collect_additional_job_info(system_utils):
    """
    Collect additional system job-related information.
    
    Args:
        system_utils: SystemUtils instance
        
    Returns:
        dict: Additional job system information
    """
    info = {
        'cron_service_status': {},
        'cron_logs': {},
        'system_timers': {},
        'job_permissions': {}
    }
    
    try:
        # Check cron service status
        cron_status = system_utils.run_command(["systemctl", "status", "cron"])
        if cron_status['success']:
            info['cron_service_status'] = {
                'status': 'active' if 'active (running)' in cron_status['stdout'] else 'inactive',
                'output': cron_status['stdout']
            }
        else:
            # Try alternative service names
            crond_status = system_utils.run_command(["systemctl", "status", "crond"])
            if crond_status['success']:
                info['cron_service_status'] = {
                    'status': 'active' if 'active (running)' in crond_status['stdout'] else 'inactive',
                    'output': crond_status['stdout']
                }
            else:
                info['cron_service_status']['error'] = 'Could not determine cron service status'
        
        # Get recent cron logs
        cron_logs = system_utils.run_command(["journalctl", "-u", "cron", "--no-pager", "-n", "50"])
        if cron_logs['success']:
            info['cron_logs'] = {
                'recent_entries': cron_logs['stdout'],
                'source': 'journalctl'
            }
        else:
            # Try alternative log locations
            syslog_cron = system_utils.run_command(["grep", "CRON", "/var/log/syslog"])
            if syslog_cron['success']:
                info['cron_logs'] = {
                    'recent_entries': syslog_cron['stdout'],
                    'source': '/var/log/syslog'
                }
            else:
                info['cron_logs']['error'] = 'Could not access cron logs'
        
        # Get systemd timers (modern alternative to cron)
        timers = system_utils.run_command(["systemctl", "list-timers", "--no-pager"])
        if timers['success']:
            info['system_timers'] = {
                'active_timers': timers['stdout']
            }
        
        # Check permissions on cron directories
        cron_dirs = ['/etc/cron.d', '/etc/cron.daily', '/etc/cron.hourly', '/etc/cron.monthly', '/etc/cron.weekly']
        for cron_dir in cron_dirs:
            perm_check = system_utils.run_command(["ls", "-ld", cron_dir])
            if perm_check['success']:
                info['job_permissions'][cron_dir] = perm_check['stdout'].strip()
        
    except Exception as e:
        info['error'] = str(e)
    
    return info


def collect_jobs():
    """
    Collect user crontab information for ALL users from /etc/passwd.
    
    Returns:
        dict: Structured user crontab data with integrated metadata similar to userAccounts format
    """
    import datetime
    import time
    system_utils = SystemUtils()
    
    try:
        # Collect user crontabs using passwd file enumeration
        user_crontabs = collect_user_crontabs_from_passwd()
        
        if 'error' in user_crontabs:
            return {
                'userCrontabs': {
                    'success': False,
                    'command': ['cat', '/etc/passwd'],
                    'execution_time': 0,
                    'return_code': -1,
                    'error': user_crontabs['error'],
                    'data': [],
                    'timestamp': time.time(),
                    'extractor': 'SEA_Jobs'
                }
            }
        
        # Calculate total execution time and determine overall success
        total_execution_time = sum(user_data.get('execution_time', 0) for user_data in user_crontabs.values())
        overall_success = any(user_data.get('success', False) for user_data in user_crontabs.values())
        
        # Convert user_crontabs dict to list format for data field
        user_data_list = []
        for username, user_data in user_crontabs.items():
            # Add username to each user's data
            user_entry = user_data.copy()
            user_entry['username'] = username
            
            # Add timestamp and collector info to all parsed entries
            if 'parsed_entries' in user_entry:
                for entry in user_entry['parsed_entries']:
                    if entry:
                        entry['timestamp'] = user_entry.get('timestamp', time.time())
                        entry['collector'] = 'SEA_Jobs'
            
            user_data_list.append(user_entry)
        
        # Structure the response similar to userAccounts format
        jobs_data = {
            'userCrontabs': {
                'success': overall_success,
                'command': ['cat', '/etc/passwd', 'and', 'crontab', '-u', '<users>', '-l'],
                'execution_time': total_execution_time,
                'return_code': 0 if overall_success else -1,
                'data': user_data_list,
                'timestamp': time.time(),
                'extractor': 'SEA_Jobs'
            }
        }
        
        return jobs_data
        
    except Exception as e:
        return {
            'userCrontabs': {
                'success': False,
                'command': ['cat', '/etc/passwd'],
                'execution_time': 0,
                'return_code': -1,
                'error': str(e),
                'data': [],
                'timestamp': time.time(),
                'extractor': 'SEA_Jobs'
            }
        }