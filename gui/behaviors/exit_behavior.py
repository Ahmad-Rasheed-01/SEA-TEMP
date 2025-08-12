"""Exit behavior management for the application."""

import time
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from ..dialogs.confirmation_dialog import ExitConfirmationDialog


class ExitBehavior(QObject):
    """Manages all exit-related behaviors and cleanup operations."""
    
    # Signals
    exit_requested = pyqtSignal()
    cleanup_completed = pyqtSignal()
    
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.exit_confirmed = False
        self.cleanup_in_progress = False
    
    def request_exit(self, force=False):
        """Request application exit with proper confirmation and cleanup.
        
        Args:
            force (bool): If True, skip confirmation dialog
        
        Returns:
            bool: True if exit was confirmed/initiated, False if cancelled
        """
        if self.cleanup_in_progress:
            return False
        
        # Check if collection is in progress
        collection_in_progress = (
            hasattr(self.main_window, 'collection_manager') and 
            self.main_window.collection_manager and 
            self.main_window.collection_manager.is_running
        )
        
        # Show confirmation dialog unless forced
        if not force and not self.exit_confirmed:
            dialog = ExitConfirmationDialog(
                parent=self.main_window,
                collection_in_progress=collection_in_progress
            )
            
            if not dialog.show_and_confirm():
                return False  # User cancelled exit
        
        # Mark exit as confirmed
        self.exit_confirmed = True
        
        # Log the exit request
        self._log_exit_request(collection_in_progress)
        
        # Perform cleanup and exit
        self._perform_cleanup_and_exit()
        
        return True
    
    def auto_exit_after_completion(self, delay_ms=500):
        """Automatically exit after successful completion with a delay.
        
        Args:
            delay_ms (int): Delay in milliseconds before exit
        """
        if self.cleanup_in_progress:
            return
        
        # Log auto-exit
        self._log_auto_exit()
        
        # Set exit as confirmed (no user interaction needed)
        self.exit_confirmed = True
        
        # Schedule delayed exit
        QTimer.singleShot(delay_ms, self._perform_cleanup_and_exit)
    
    def _perform_cleanup_and_exit(self):
        """Perform cleanup operations and exit the application."""
        if self.cleanup_in_progress:
            return
        
        self.cleanup_in_progress = True
        
        try:
            # Emit cleanup signal
            self.exit_requested.emit()
            
            # Perform cleanup operations
            self._cleanup_collection_manager()
            self._cleanup_signals()
            
            # Emit cleanup completed signal
            self.cleanup_completed.emit()
            
            # Final exit log
            self._log_final_exit()
            
            # Quit the application
            QApplication.quit()
            
        except Exception as e:
            # Don't let cleanup errors prevent exit
            print(f"Warning: Error during cleanup: {e}")
            QApplication.quit()
    
    def _cleanup_collection_manager(self):
        """Clean up the collection manager and stop any running collections."""
        try:
            if (hasattr(self.main_window, 'collection_manager') and 
                self.main_window.collection_manager):
                
                # Stop any running collection
                if self.main_window.collection_manager.is_running:
                    self.main_window.collection_manager.stop_collection()
                    
                    # Wait a short time for threads to stop gracefully
                    time.sleep(0.5)
                    
        except Exception as e:
            print(f"Warning: Error cleaning up collection manager: {e}")
    
    def _cleanup_signals(self):
        """Disconnect all signals to prevent issues during shutdown."""
        try:
            if (hasattr(self.main_window, 'collection_manager') and 
                self.main_window.collection_manager):
                
                # Disconnect collection manager signals
                manager = self.main_window.collection_manager
                signals_to_disconnect = [
                    'progress_updated', 'task_started', 'task_completed',
                    'task_failed', 'all_completed', 'error_occurred'
                ]
                
                for signal_name in signals_to_disconnect:
                    if hasattr(manager, signal_name):
                        try:
                            getattr(manager, signal_name).disconnect()
                        except:
                            pass  # Ignore if already disconnected
                            
        except Exception as e:
            print(f"Warning: Error disconnecting signals: {e}")
    
    def _log_exit_request(self, collection_in_progress):
        """Log the exit request."""
        try:
            from infrastructure.logging import get_logger
            logger = get_logger()
            
            if collection_in_progress:
                logger.info("Application exit requested during collection")
            else:
                logger.info("Application exit requested")
                
        except Exception:
            pass  # Don't fail if logging fails
    
    def _log_auto_exit(self):
        """Log automatic exit after completion."""
        try:
            from infrastructure.logging import get_logger
            logger = get_logger()
            logger.info("Auto-exit triggered after successful completion")
            
        except Exception:
            pass  # Don't fail if logging fails
    
    def _log_final_exit(self):
        """Log the final exit message."""
        try:
            from infrastructure.logging import get_logger
            logger = get_logger()
            logger.info("===== SEA Application Exited (code: 0) =====")
            
        except Exception:
            pass  # Don't fail if logging fails
    
    def cleanup(self):
        """Perform cleanup operations for exit behavior."""
        try:
            # Log final exit message
            self._log_final_exit()
            
            # Cleanup logging to prevent file descriptor errors
            from infrastructure.logging.logger import cleanup_logging
            cleanup_logging()
            
        except Exception:
            pass  # Don't fail if cleanup fails
    
    def is_exit_confirmed(self):
        """Check if exit has been confirmed.
        
        Returns:
            bool: True if exit was confirmed
        """
        return self.exit_confirmed
    
    def is_cleanup_in_progress(self):
        """Check if cleanup is currently in progress.
        
        Returns:
            bool: True if cleanup is in progress
        """
        return self.cleanup_in_progress
    
    def handle_close_event(self, event):
        """Handle window close event.
        
        Args:
            event: QCloseEvent from the main window
            
        Returns:
            bool: True if the close event should be accepted, False to ignore
        """
        # Request exit through normal flow
        if self.request_exit():
            # Exit was confirmed, accept the close event
            event.accept()
            return True
        else:
            # Exit was cancelled, ignore the close event
            event.ignore()
            return False