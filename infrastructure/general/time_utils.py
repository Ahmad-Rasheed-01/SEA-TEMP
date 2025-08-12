"""Time utilities for SEA infrastructure."""

import time
from datetime import datetime, timedelta, timezone
from typing import Optional, Union, Dict, Any
from infrastructure.logging import get_logger


class TimeUtils:
    """Time-related utilities for SEA operations."""
    
    def __init__(self):
        """Initialize time utilities."""
        self.logger = get_logger()
    
    @staticmethod
    def get_current_timestamp() -> str:
        """
        Get current timestamp in ISO format.
        
        Returns:
            str: Current timestamp in ISO format
        """
        return datetime.now().isoformat()
    
    @staticmethod
    def get_current_utc_timestamp() -> str:
        """
        Get current UTC timestamp in ISO format.
        
        Returns:
            str: Current UTC timestamp in ISO format
        """
        return datetime.now(timezone.utc).isoformat()
    
    @staticmethod
    def get_timestamp_for_filename() -> str:
        """
        Get timestamp suitable for use in filenames.
        
        Returns:
            str: Timestamp in format YYYYMMDD_HHMMSS
        """
        return datetime.now().strftime("%Y%m%d_%H%M%S")
    
    @staticmethod
    def get_date_for_filename() -> str:
        """
        Get date suitable for use in filenames.
        
        Returns:
            str: Date in format YYYYMMDD
        """
        return datetime.now().strftime("%Y%m%d")
    
    @staticmethod
    def get_unix_timestamp() -> float:
        """
        Get current Unix timestamp with microsecond precision.
        
        Returns:
            float: Current Unix timestamp (e.g., 1786025904.494154)
        """
        return time.time()
    
    @staticmethod
    def parse_timestamp(timestamp_str: str) -> Optional[datetime]:
        """
        Parse timestamp string into datetime object.
        
        Args:
            timestamp_str: Timestamp string to parse
            
        Returns:
            datetime: Parsed datetime object, None if parsing fails
        """
        formats = [
            "%Y-%m-%dT%H:%M:%S.%f",  # ISO with microseconds
            "%Y-%m-%dT%H:%M:%S",     # ISO without microseconds
            "%Y-%m-%d %H:%M:%S.%f",  # Space separated with microseconds
            "%Y-%m-%d %H:%M:%S",     # Space separated without microseconds
            "%Y%m%d_%H%M%S",         # Filename format
            "%Y-%m-%d",              # Date only
            "%Y%m%d"                 # Date only compact
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue
        
        return None
    
    @staticmethod
    def format_timestamp(dt: datetime, format_type: str = 'iso') -> Union[str, float]:
        """
        Format datetime object to string or Unix timestamp.
        
        Args:
            dt: Datetime object to format
            format_type: Format type ('iso', 'filename', 'readable', 'date', 'unix')
            
        Returns:
            Union[str, float]: Formatted timestamp string or Unix timestamp
        """
        if format_type == 'iso':
            return dt.isoformat()
        elif format_type == 'filename':
            return dt.strftime("%Y%m%d_%H%M%S")
        elif format_type == 'readable':
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        elif format_type == 'date':
            return dt.strftime("%Y-%m-%d")
        elif format_type == 'unix':
            return dt.timestamp()
        else:
            return dt.isoformat()
    
    @staticmethod
    def get_time_difference(start_time: Union[datetime, str], end_time: Union[datetime, str] = None) -> Dict[str, Any]:
        """
        Calculate time difference between two timestamps.
        
        Args:
            start_time: Start timestamp (datetime or string)
            end_time: End timestamp (datetime or string), current time if None
            
        Returns:
            Dict[str, Any]: Time difference information
        """
        # Parse start time if string
        if isinstance(start_time, str):
            start_dt = TimeUtils.parse_timestamp(start_time)
            if start_dt is None:
                return {'error': f'Invalid start time format: {start_time}'}
        else:
            start_dt = start_time
        
        # Parse end time if string, use current time if None
        if end_time is None:
            end_dt = datetime.now()
        elif isinstance(end_time, str):
            end_dt = TimeUtils.parse_timestamp(end_time)
            if end_dt is None:
                return {'error': f'Invalid end time format: {end_time}'}
        else:
            end_dt = end_time
        
        # Calculate difference
        diff = end_dt - start_dt
        total_seconds = diff.total_seconds()
        
        return {
            'start_time': start_dt.isoformat(),
            'end_time': end_dt.isoformat(),
            'total_seconds': total_seconds,
            'total_minutes': total_seconds / 60,
            'total_hours': total_seconds / 3600,
            'total_days': total_seconds / 86400,
            'formatted': TimeUtils.format_duration(total_seconds)
        }
    
    @staticmethod
    def format_duration(seconds: float) -> str:
        """
        Format duration in seconds to human-readable format.
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            str: Formatted duration
        """
        if seconds < 0:
            return "0s"
        
        if seconds < 60:
            return f"{seconds:.1f}s"
        
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        
        if minutes < 60:
            if remaining_seconds > 0:
                return f"{minutes}m {remaining_seconds:.1f}s"
            else:
                return f"{minutes}m"
        
        hours = minutes // 60
        remaining_minutes = minutes % 60
        
        if hours < 24:
            if remaining_minutes > 0 or remaining_seconds > 0:
                return f"{hours}h {remaining_minutes}m"
            else:
                return f"{hours}h"
        
        days = hours // 24
        remaining_hours = hours % 24
        
        if remaining_hours > 0:
            return f"{days}d {remaining_hours}h"
        else:
            return f"{days}d"
    
    @staticmethod
    def add_time_to_timestamp(timestamp: Union[datetime, str], **kwargs) -> datetime:
        """
        Add time to a timestamp.
        
        Args:
            timestamp: Base timestamp (datetime or string)
            **kwargs: Time components to add (days, hours, minutes, seconds, etc.)
            
        Returns:
            datetime: New timestamp with added time
        """
        # Parse timestamp if string
        if isinstance(timestamp, str):
            dt = TimeUtils.parse_timestamp(timestamp)
            if dt is None:
                raise ValueError(f'Invalid timestamp format: {timestamp}')
        else:
            dt = timestamp
        
        # Add time delta
        delta = timedelta(**kwargs)
        return dt + delta
    
    @staticmethod
    def is_timestamp_recent(timestamp: Union[datetime, str], max_age_seconds: int) -> bool:
        """
        Check if a timestamp is within a specified age.
        
        Args:
            timestamp: Timestamp to check (datetime or string)
            max_age_seconds: Maximum age in seconds
            
        Returns:
            bool: True if timestamp is recent enough
        """
        # Parse timestamp if string
        if isinstance(timestamp, str):
            dt = TimeUtils.parse_timestamp(timestamp)
            if dt is None:
                return False
        else:
            dt = timestamp
        
        # Calculate age
        age = (datetime.now() - dt).total_seconds()
        return age <= max_age_seconds
    
    @staticmethod
    def get_time_ranges(start_date: str, end_date: str, interval_hours: int = 24) -> list:
        """
        Generate time ranges between two dates.
        
        Args:
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)
            interval_hours: Interval in hours
            
        Returns:
            list: List of (start, end) datetime tuples
        """
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            
            ranges = []
            current = start_dt
            interval = timedelta(hours=interval_hours)
            
            while current < end_dt:
                range_end = min(current + interval, end_dt)
                ranges.append((current, range_end))
                current = range_end
            
            return ranges
            
        except ValueError as e:
            raise ValueError(f"Invalid date format. Use YYYY-MM-DD: {e}")


class Timer:
    """Simple timer class for measuring execution time."""
    
    def __init__(self, name: str = "Timer"):
        """Initialize timer with optional name."""
        self.name = name
        self.start_time = None
        self.end_time = None
        self.logger = get_logger()
    
    def start(self):
        """Start the timer."""
        self.start_time = time.time()
        self.end_time = None
        self.logger.debug(f"{self.name} started")
    
    def stop(self) -> float:
        """
        Stop the timer and return elapsed time.
        
        Returns:
            float: Elapsed time in seconds
        """
        if self.start_time is None:
            raise RuntimeError("Timer not started")
        
        self.end_time = time.time()
        elapsed = self.end_time - self.start_time
        self.logger.debug(f"{self.name} completed in {TimeUtils.format_duration(elapsed)}")
        return elapsed
    
    def elapsed(self) -> float:
        """
        Get elapsed time without stopping the timer.
        
        Returns:
            float: Elapsed time in seconds
        """
        if self.start_time is None:
            return 0.0
        
        current_time = time.time()
        return current_time - self.start_time
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()