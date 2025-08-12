"""Collection behavior management for the application."""

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot
from ..dialogs.error_dialog import CollectionErrorDialog
from ..dialogs.confirmation_dialog import CancelCollectionDialog
from ..dialogs.completion_dialog import CompletionDialog
from ..dialogs.confirmation_dialog import ConfirmationDialog
from core.orchestration import CollectionManager


class CollectionBehavior(QObject):
    """Manages collection-related behaviors and workflows."""
    
    # Signals
    collection_started = pyqtSignal()
    collection_stopped = pyqtSignal()
    collection_completed = pyqtSignal(dict)  # results_summary
    collection_error = pyqtSignal(str)  # error_message
    status_updated = pyqtSignal(str)  # status_message
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.collection_manager = None
        self.is_collection_running = False
        
        # Get management systems from main window
        self.error_manager = getattr(main_window, 'error_manager', None)
        self.app_state = getattr(main_window, 'app_state', None)
        self.config_manager = getattr(main_window, 'config_manager', None)
    
    def start_collection(self):
        """Start the unified collection process.
        
        Returns:
            bool: True if collection started successfully, False otherwise
        """
        # Validate prerequisites
        if not self._validate_collection_prerequisites():
            return False
        
        # Get configuration
        config = self._get_collection_configuration()
        if not config:
            return False
        
        try:
            # Create collection manager
            self.collection_manager = CollectionManager(config['output_path'])
            
            # Connect signals
            self._connect_collection_signals()
            
            # Start collection based on configuration
            self._start_collection_tasks(config)
            
            # Update UI state
            self.is_collection_running = True
            self._update_ui_for_collection_start()
            
            # Update application state
            if self.app_state:
                self.app_state.set_collection_state('running')
            
            # Emit started signal
            self.collection_started.emit()
            
            self.status_updated.emit("🚀 Collection started successfully")
            return True
            
        except Exception as e:
            error_msg = f"Failed to start collection: {str(e)}"
            self._show_collection_error(error_msg, "Collection Start")
            return False
    
    def stop_collection(self, show_confirmation=True):
        """Stop the current collection process.
        
        Args:
            show_confirmation (bool): Whether to show confirmation dialog
        
        Returns:
            bool: True if collection was stopped, False if cancelled
        """
        if not self.is_collection_running:
            self.status_updated.emit("ℹ️ No collection in progress to stop")
            return False
        
        # Show confirmation dialog if requested
        if show_confirmation:
            dialog = CancelCollectionDialog(parent=self.main_window)
            if not dialog.show_and_confirm():
                return False  # User cancelled the stop request
        
        try:
            # Stop the collection manager
            if self.collection_manager and self.collection_manager.is_running:
                self.collection_manager.stop_collection()
            
            # Update state
            self.is_collection_running = False
            self._update_ui_for_collection_stop()
            
            # Update application state
            if self.app_state:
                self.app_state.set_collection_state('cancelled')
            
            # Emit stopped signal
            self.collection_stopped.emit()
            
            self.status_updated.emit("⏹️ Collection stopped by user")
            return True
            
        except Exception as e:
            error_msg = f"Error stopping collection: {str(e)}"
            self._show_collection_error(error_msg, "Collection Stop")
            return False
    
    def _validate_collection_prerequisites(self):
        """Validate that all prerequisites for collection are met.
        
        Returns:
            bool: True if prerequisites are met
        """
        # Check if collection is already running
        if self.is_collection_running:
            dialog = ConfirmationDialog(
                parent=self.main_window,
                title="Collection In Progress",
                message="A collection is already in progress. Please wait for it to complete or stop it first.",
                confirm_text="OK",
                cancel_text=None  # Single button dialog
            )
            dialog.exec_()
            return False
        
        # Check output path
        output_path = self.main_window.content_area.get_output_path()
        if not output_path:
            dialog = ConfirmationDialog(
                parent=self.main_window,
                title="No Output Path",
                message="Please select an output directory before starting collection.",
                confirm_text="OK",
                cancel_text=None  # Single button dialog
            )
            dialog.exec_()
            return False
        
        return True
    
    def _get_collection_configuration(self):
        """Get the collection configuration from UI.
        
        Returns:
            dict: Configuration dictionary or None if invalid
        """
        try:
            # Get configuration from UI components
            output_path = self.main_window.content_area.get_output_path()
            collection_options = self.main_window.content_area.get_collection_options()
            
            # Check if at least one option is selected
            has_artifacts = any(collection_options.values())
            
            if not has_artifacts:
                dialog = ConfirmationDialog(
                    parent=self.main_window,
                    title="No Options Selected",
                    message="Please select at least one collection option before starting.",
                    confirm_text="OK",
                    cancel_text=None  # Single button dialog
                )
                dialog.exec_()
                return None
            
            return {
                'output_path': output_path,
                'collection_options': collection_options
            }
            
        except Exception as e:
            self._show_collection_error(f"Error getting configuration: {str(e)}", "Configuration")
            return None
    
    def _connect_collection_signals(self):
        """Connect collection manager signals to handlers."""
        if not self.collection_manager:
            return
        
        # Connect progress and status signals
        self.collection_manager.progress_updated.connect(self._handle_progress_update)
        self.collection_manager.task_started.connect(self._handle_task_started)
        self.collection_manager.task_completed.connect(self._handle_task_completed)
        self.collection_manager.task_failed.connect(self._handle_task_failed)
        self.collection_manager.all_completed.connect(self._handle_all_completed)
        self.collection_manager.error_occurred.connect(self._handle_collection_error)
    
    def _start_collection_tasks(self, config):
        """Start the actual collection tasks.
        
        Args:
            config (dict): Collection configuration
        """
        # Add unified collection task for artifacts
        if any(config['collection_options'].values()):
            self.collection_manager.add_unified_task(
                name="Unified Collection",
                output_path=config['output_path'],
                collection_options=config['collection_options']
            )
        
        # Start all configured tasks
        self.collection_manager.start_collection()
    
    def _update_ui_for_collection_start(self):
        """Update UI state when collection starts."""
        if hasattr(self.main_window, 'footer'):
            self.main_window.footer.set_collection_in_progress(True)
        
        if hasattr(self.main_window.content_area, 'reset_status'):
            self.main_window.content_area.reset_status()
    
    def _update_ui_for_collection_stop(self):
        """Update UI state when collection stops."""
        if hasattr(self.main_window, 'footer'):
            self.main_window.footer.set_collection_in_progress(False)
    
    def _show_collection_error(self, error_message, task_name=""):
        """Show a collection error dialog.
        
        Args:
            error_message (str): The error message
            task_name (str): Name of the task that failed
        """
        # Use error manager if available, otherwise fallback to dialog
        if self.error_manager:
            self.error_manager.handle_error(
                'collection', f"{task_name}: {error_message}" if task_name else error_message
            )
        else:
            dialog = CollectionErrorDialog(
                parent=self.main_window,
                error_message=error_message,
                task_name=task_name
            )
            dialog.show_and_handle()
        
        # Emit error signal
        self.collection_error.emit(error_message)
    
    def _show_completion_dialog(self, results_summary):
        """Show the completion dialog and handle results.
        
        Args:
            results_summary (dict): Summary of collection results
        
        Returns:
            str: Action taken ('close', 'open_folder', 'view_results')
        """
        dialog = CompletionDialog(
            parent=self.main_window,
            results_summary=results_summary
        )
        
        # Connect dialog signals
        dialog.view_results_requested.connect(self._handle_view_results_request)
        
        # Show dialog and handle result
        action = dialog.show_and_handle()
        
        # Return the action taken
        return action
    
    def _should_auto_exit_after_close(self, results_summary):
        """Determine if application should auto-exit after Close button is clicked.
        
        Args:
            results_summary (dict): Summary of collection results
            
        Returns:
            bool: True if should auto-exit
        """
        # Disable auto-exit - let users manually close the application
        # The Close button should only close the dialog, not exit the application
        return False
    
    # Signal handlers
    @pyqtSlot(str, int)
    def _handle_progress_update(self, message, progress):
        """Handle progress updates from collection manager."""
        if hasattr(self.main_window.content_area, 'update_progress'):
            self.main_window.content_area.update_progress(progress)
        if hasattr(self.main_window.content_area, 'update_status'):
            self.main_window.content_area.update_status(message)
    
    @pyqtSlot(str)
    def _handle_task_started(self, task_name):
        """Handle task started signal."""
        self.status_updated.emit(f"Started: {task_name}")
    
    @pyqtSlot(str, str)
    def _handle_task_completed(self, task_name, result_file):
        """Handle task completed signal."""
        self.status_updated.emit(f"Completed: {task_name}")
    
    @pyqtSlot(str, str)
    def _handle_task_failed(self, task_name, error_message):
        """Handle task failed signal."""
        self.status_updated.emit(f"Failed: {task_name} - {error_message}")
    
    @pyqtSlot(dict)
    def _handle_all_completed(self, results_summary):
        """Handle all tasks completed signal."""
        # Update UI state
        self.is_collection_running = False
        self._update_ui_for_collection_stop()
        
        # Update application state
        if self.app_state:
            self.app_state.set_collection_state('completed')
        
        # Show completion dialog
        action_taken = self._show_completion_dialog(results_summary)
        
        # Emit completion signal
        self.collection_completed.emit(results_summary)
        
        # Handle auto-exit only if Close button was clicked and conditions are met
        if (action_taken == 'close' and 
            hasattr(self.main_window, 'exit_behavior') and
            self._should_auto_exit_after_close(results_summary)):
            self.main_window.exit_behavior.auto_exit_after_completion()
    
    @pyqtSlot(str)
    def _handle_collection_error(self, error_message):
        """Handle collection error signal."""
        self.is_collection_running = False
        self._update_ui_for_collection_stop()
        
        # Update application state
        if self.app_state:
            self.app_state.set_collection_state('failed')
        
        self._show_collection_error(error_message)
    
    @pyqtSlot(str)
    def _handle_view_results_request(self, collection_path):
        """Handle request to view collection results."""
        if hasattr(self.main_window.content_area, 'load_results'):
            self.main_window.content_area.load_results(collection_path)
    
    def get_collection_status(self):
        """Get current collection status.
        
        Returns:
            dict: Status information
        """
        return {
            'is_running': self.is_collection_running,
            'manager_exists': self.collection_manager is not None,
            'manager_running': (
                self.collection_manager.is_running 
                if self.collection_manager else False
            )
        }