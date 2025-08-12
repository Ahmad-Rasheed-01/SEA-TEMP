"""Centralized application state management."""

from datetime import datetime
from PyQt5.QtCore import QObject, pyqtSignal
from enum import Enum


class CollectionState(Enum):
    """Enumeration for collection states."""
    IDLE = "idle"
    PREPARING = "preparing"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"


class UIState(Enum):
    """Enumeration for UI states."""
    ENABLED = "enabled"
    DISABLED = "disabled"
    READONLY = "readonly"


class ApplicationState(QObject):
    """Centralized application state management."""
    
    state_changed = pyqtSignal(str, object)  # state_key, new_value
    collection_state_changed = pyqtSignal(str, str)  # old_state, new_state
    progress_updated = pyqtSignal(int, str)  # progress_percentage, current_task
    ui_state_changed = pyqtSignal(str)  # new_ui_state
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = {
            # Collection state
            'collection_state': CollectionState.IDLE,
            'collection_progress': 0,
            'current_task': None,
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'collection_start_time': None,
            'collection_end_time': None,
            
            # Output and results
            'output_path': None,
            'last_results': None,
            'results_available': False,
            'collection_size': 0,
            
            # UI state
            'ui_state': UIState.ENABLED,
            'main_window_visible': True,
            'dialogs_open': [],
            

            
            # Error tracking
            'last_error': None,
            'error_count': 0,
            'warnings_count': 0,
            
            # Application state
            'app_initialized': False,
            'config_loaded': False,
            'auto_exit_enabled': True
        }
        
        self._state_history = []
        self._max_history = 50
    
    def set_state(self, key, value, emit_signal=True):
        """Update state and optionally emit signal.
        
        Args:
            key (str): State key
            value: New value
            emit_signal (bool): Whether to emit state_changed signal
        """
        old_value = self._state.get(key)
        
        if old_value != value:
            # Record state change in history
            self._record_state_change(key, old_value, value)
            
            # Update state
            self._state[key] = value
            
            # Handle special state changes
            self._handle_special_state_change(key, old_value, value)
            
            # Emit signal if requested
            if emit_signal:
                self.state_changed.emit(key, value)
    
    def get_state(self, key, default=None):
        """Get state value.
        
        Args:
            key (str): State key
            default: Default value if key not found
            
        Returns:
            State value or default
        """
        return self._state.get(key, default)
    
    def get_all_state(self):
        """Get all state data.
        
        Returns:
            dict: Copy of all state data
        """
        return self._state.copy()
    
    def _record_state_change(self, key, old_value, new_value):
        """Record state change in history."""
        change_record = {
            'timestamp': datetime.now().isoformat(),
            'key': key,
            'old_value': str(old_value),
            'new_value': str(new_value)
        }
        
        self._state_history.append(change_record)
        
        # Limit history size
        if len(self._state_history) > self._max_history:
            self._state_history.pop(0)
    
    def _handle_special_state_change(self, key, old_value, new_value):
        """Handle special state changes that require additional processing."""
        if key == 'collection_state':
            self.collection_state_changed.emit(
                old_value.value if isinstance(old_value, CollectionState) else str(old_value),
                new_value.value if isinstance(new_value, CollectionState) else str(new_value)
            )
            
            # Update timestamps
            if new_value == CollectionState.RUNNING:
                self._state['collection_start_time'] = datetime.now()
            elif new_value in [CollectionState.COMPLETED, CollectionState.FAILED, CollectionState.CANCELLED]:
                self._state['collection_end_time'] = datetime.now()
        
        elif key == 'ui_state':
            self.ui_state_changed.emit(
                new_value.value if isinstance(new_value, UIState) else str(new_value)
            )
        
        elif key in ['collection_progress', 'current_task']:
            progress = self._state.get('collection_progress', 0)
            task = self._state.get('current_task', '')
            self.progress_updated.emit(progress, task or '')
    
    def set_collection_state(self, state):
        """Set collection state with validation.
        
        Args:
            state (CollectionState or str): New collection state
        """
        if isinstance(state, str):
            try:
                state = CollectionState(state)
            except ValueError:
                raise ValueError(f"Invalid collection state: {state}")
        
        self.set_state('collection_state', state)
    
    def get_collection_state(self):
        """Get current collection state.
        
        Returns:
            CollectionState: Current collection state
        """
        return self._state.get('collection_state', CollectionState.IDLE)
    
    def is_collection_running(self):
        """Check if collection is currently running.
        
        Returns:
            bool: True if collection is running
        """
        return self.get_collection_state() == CollectionState.RUNNING
    
    def is_collection_active(self):
        """Check if collection is in any active state.
        
        Returns:
            bool: True if collection is active (preparing, running, or cancelling)
        """
        active_states = [CollectionState.PREPARING, CollectionState.RUNNING, CollectionState.CANCELLING]
        return self.get_collection_state() in active_states
    
    def update_progress(self, progress, task=None):
        """Update collection progress.
        
        Args:
            progress (int): Progress percentage (0-100)
            task (str, optional): Current task description
        """
        self.set_state('collection_progress', max(0, min(100, progress)), emit_signal=False)
        
        if task is not None:
            self.set_state('current_task', task, emit_signal=False)
        
        # Emit combined progress signal
        self.progress_updated.emit(
            self._state['collection_progress'],
            self._state.get('current_task', '')
        )
    
    def increment_task_counter(self, task_type='completed'):
        """Increment task counters.
        
        Args:
            task_type (str): Type of task ('completed', 'failed', 'total')
        """
        counter_key = f"{task_type}_tasks"
        if counter_key in self._state:
            current_count = self._state[counter_key]
            self.set_state(counter_key, current_count + 1)
    
    def reset_collection_state(self):
        """Reset collection-related state to initial values."""
        collection_reset_keys = [
            'collection_state', 'collection_progress', 'current_task',
            'total_tasks', 'completed_tasks', 'failed_tasks',
            'collection_start_time', 'collection_end_time'
        ]
        
        reset_values = {
            'collection_state': CollectionState.IDLE,
            'collection_progress': 0,
            'current_task': None,
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'collection_start_time': None,
            'collection_end_time': None
        }
        
        for key in collection_reset_keys:
            if key in reset_values:
                self.set_state(key, reset_values[key])
    
    def set_ui_state(self, state):
        """Set UI state with validation.
        
        Args:
            state (UIState or str): New UI state
        """
        if isinstance(state, str):
            try:
                state = UIState(state)
            except ValueError:
                raise ValueError(f"Invalid UI state: {state}")
        
        self.set_state('ui_state', state)
    
    def get_ui_state(self):
        """Get current UI state.
        
        Returns:
            UIState: Current UI state
        """
        return self._state.get('ui_state', UIState.ENABLED)
    
    def is_ui_enabled(self):
        """Check if UI is enabled.
        
        Returns:
            bool: True if UI is enabled
        """
        return self.get_ui_state() == UIState.ENABLED
    
    def add_open_dialog(self, dialog_name):
        """Add dialog to open dialogs list.
        
        Args:
            dialog_name (str): Name of the dialog
        """
        open_dialogs = self._state.get('dialogs_open', [])
        if dialog_name not in open_dialogs:
            open_dialogs.append(dialog_name)
            self.set_state('dialogs_open', open_dialogs)
    
    def remove_open_dialog(self, dialog_name):
        """Remove dialog from open dialogs list.
        
        Args:
            dialog_name (str): Name of the dialog
        """
        open_dialogs = self._state.get('dialogs_open', [])
        if dialog_name in open_dialogs:
            open_dialogs.remove(dialog_name)
            self.set_state('dialogs_open', open_dialogs)
    
    def has_open_dialogs(self):
        """Check if any dialogs are open.
        
        Returns:
            bool: True if dialogs are open
        """
        return len(self._state.get('dialogs_open', [])) > 0
    
    def set_error(self, error_message, error_type='general'):
        """Set last error and increment error count.
        
        Args:
            error_message (str): Error message
            error_type (str): Type of error
        """
        error_info = {
            'message': error_message,
            'type': error_type,
            'timestamp': datetime.now().isoformat()
        }
        
        self.set_state('last_error', error_info)
        
        error_count = self._state.get('error_count', 0)
        self.set_state('error_count', error_count + 1)
    
    def clear_error(self):
        """Clear last error."""
        self.set_state('last_error', None)
    
    def get_collection_duration(self):
        """Get collection duration if available.
        
        Returns:
            float or None: Duration in seconds, or None if not available
        """
        start_time = self._state.get('collection_start_time')
        end_time = self._state.get('collection_end_time')
        
        if start_time and end_time:
            if isinstance(start_time, str):
                start_time = datetime.fromisoformat(start_time)
            if isinstance(end_time, str):
                end_time = datetime.fromisoformat(end_time)
            
            return (end_time - start_time).total_seconds()
        
        return None
    
    def get_state_history(self, limit=None):
        """Get state change history.
        
        Args:
            limit (int, optional): Limit number of history entries
            
        Returns:
            list: State change history
        """
        if limit:
            return self._state_history[-limit:]
        return self._state_history.copy()
    
    def get_state_summary(self):
        """Get summary of current application state.
        
        Returns:
            dict: State summary
        """
        collection_state = self.get_collection_state()
        ui_state = self.get_ui_state()
        
        return {
            'collection': {
                'state': collection_state.value,
                'progress': self._state.get('collection_progress', 0),
                'current_task': self._state.get('current_task'),
                'is_running': self.is_collection_running(),
                'is_active': self.is_collection_active()
            },
            'ui': {
                'state': ui_state.value,
                'enabled': self.is_ui_enabled(),
                'open_dialogs': len(self._state.get('dialogs_open', [])),
                'main_window_visible': self._state.get('main_window_visible', True)
            },
            'results': {
                'available': self._state.get('results_available', False),
                'output_path': self._state.get('output_path'),
                'collection_size': self._state.get('collection_size', 0)
            },
            'errors': {
                'last_error': self._state.get('last_error'),
                'error_count': self._state.get('error_count', 0),
                'warnings_count': self._state.get('warnings_count', 0)
            }
        }
    
    def export_state(self, include_history=False):
        """Export current state for debugging or logging.
        
        Args:
            include_history (bool): Whether to include state history
            
        Returns:
            dict: Exported state data
        """
        export_data = {
            'timestamp': datetime.now().isoformat(),
            'state': self.get_all_state(),
            'summary': self.get_state_summary()
        }
        
        if include_history:
            export_data['history'] = self.get_state_history()
        
        return export_data