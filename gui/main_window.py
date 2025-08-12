from PyQt5.QtWidgets import QMainWindow, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt, pyqtSlot, QTimer
from PyQt5.QtGui import QIcon
import os

# Import directly from the gui and core modules
from gui.layouts import Header, Footer
from gui.content_area import ContentArea
from gui.styling import apply_styles
from core.orchestration import CollectionManager

# Import new modular components
from gui.dialogs import CompletionDialog
from gui.behaviors import ExitBehavior, CollectionBehavior
from gui.config_management import ConfigurationManager
from gui.error_handling import ErrorManager
from gui.state import ApplicationState
from gui.resources import ResourceManager
from gui.menus import MenuManager
from infrastructure.logging.logger import cleanup_logging


class MainWindow(QMainWindow):
    """
    Main application window.
    """
    
    def __init__(self):
        """
        Initialize the main window.
        """
        super().__init__()
        self.collection_manager = None
        self.results_file = None
        
        # Initialize new management systems
        self.config_manager = ConfigurationManager()
        self.error_manager = ErrorManager()
        self.app_state = ApplicationState()
        self.resource_manager = ResourceManager()
        
        # Register this window with resource manager
        self.resource_manager.register_widget(self)
        
        # Initialize behavior managers
        self.exit_behavior = ExitBehavior(self)
        self.collection_behavior = CollectionBehavior(self)
        
        # Legacy compatibility flags
        self.exit_confirmed = False
        
        self.setup_ui()
        self.setup_menu_bar()
        self.connect_signals()
        self.setup_management_connections()
    
    def _cleanup_before_exit(self):
        """
        Perform cleanup operations before application exit.
        """
        self.exit_behavior.cleanup()
        self.resource_manager.cleanup_all()
        # Cleanup logging to prevent file descriptor errors
        cleanup_logging()
        
    def setup_management_connections(self):
        """
        Set up connections between management systems and UI components.
        """
        # Connect error manager signals
        self.error_manager.error_occurred.connect(self.handle_error)
        
        # Connect configuration manager signals
        self.config_manager.config_changed.connect(self.handle_config_change)
        
        # Connect state manager signals
        self.app_state.state_changed.connect(self.handle_state_change)
        
        # Connect content area config changes to config manager
        if hasattr(self.content_area, 'output_config'):
            self.content_area.output_config.config_changed.connect(
                lambda: self.config_manager.update_config(
                    'output', {'output_path': self.content_area.output_config.get_output_path()}
                )
            )
        

        
        if hasattr(self.content_area, 'collection_options'):
            self.content_area.collection_options.config_changed.connect(
                lambda: self.config_manager.update_config(
                    'collection_options', self.content_area.collection_options.get_selected_options()
                )
            )
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Set window properties
        self.setWindowTitle("System Evidence Analyzer")
        
        # Set window icon using the same logo as header
        from infrastructure.general.system_utils import SystemUtils
        logo_path = SystemUtils.get_resource_path(os.path.join('gui', 'resources', 'logo.jpeg'))
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))
        
        # Apply application-wide styles
        apply_styles(self)
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Add header
        self.header = Header()
        main_layout.addWidget(self.header)
        
        # Add content area
        self.content_area = ContentArea()
        main_layout.addWidget(self.content_area)
        
        # Add footer
        self.footer = Footer()
        main_layout.addWidget(self.footer)
        
        # Use QTimer to ensure window maximizes after it's fully shown
        QTimer.singleShot(100, self._ensure_maximized)
    
    def _ensure_maximized(self):
        """Ensure the window is maximized after it's fully displayed."""
        self.setWindowState(Qt.WindowMaximized)
        self.showMaximized()
    
    def setup_menu_bar(self):
        """
        Set up the application menu bar using the MenuManager.
        """
        # Create menu manager
        self.menu_manager = MenuManager(self)
        
        # Set up standard menus (File, Tools, Help)
        self.menu_manager.setup_standard_menus()
        
        # Update menu state based on collection status
        self.update_menu_state()
    
    def open_network_capture(self):
        """
        Open the network capture dialog.
        """
        # Check if collection is in progress
        if self.app_state.get_state('collection_state') == 'running':
            from gui.dialogs.confirmation_dialog import ConfirmationDialog
            dialog = ConfirmationDialog(
                self,
                "Collection in Progress",
                "A collection is currently running. Please wait for it to complete or cancel it before starting network capture.",
                show_cancel=False
            )
            dialog.exec_()
            return
        
        try:
            from gui.dialogs.network_capture_dialog import NetworkCaptureDialog
            dialog = NetworkCaptureDialog(self)
            dialog.exec_()
        except ImportError:
            from gui.dialogs.error_dialog import ErrorDialog
            error_dialog = ErrorDialog(
                self,
                "Feature Not Available",
                "Network capture functionality is not yet implemented."
            )
            error_dialog.exec_()
    
    def open_memory_dump(self):
        """
        Open the memory dump dialog.
        """
        # Check if collection is in progress
        if self.app_state.get_state('collection_state') == 'running':
            from gui.dialogs.confirmation_dialog import ConfirmationDialog
            dialog = ConfirmationDialog(
                self,
                "Collection in Progress",
                "A collection is currently running. Please wait for it to complete or cancel it before starting memory dump.",
                show_cancel=False
            )
            dialog.exec_()
            return
        
        try:
            from gui.dialogs.memory_dump_dialog import MemoryDumpDialog
            dialog = MemoryDumpDialog(self)
            dialog.exec_()
        except ImportError:
            from gui.dialogs.error_dialog import ErrorDialog
            error_dialog = ErrorDialog(
                self,
                "Feature Not Available",
                "Memory dump functionality is not yet implemented."
            )
            error_dialog.exec_()
    
    def show_about(self):
        """
        Show the about dialog.
        """
        from gui.dialogs.confirmation_dialog import ConfirmationDialog
        dialog = ConfirmationDialog(
            self,
            "About System Evidence Aggregator",
            "System Evidence Aggregator (SEA)\n\nA comprehensive digital forensics collection utility for LITE.\n\nVersion: 1.0\nDeveloped for Linux Investigation Triage Environment",
            confirm_text="OK",
            cancel_text=""
        )
        dialog.exec_()
    
    def show_help(self):
        """
        Show the help content dialog.
        """
        from gui.dialogs.confirmation_dialog import ConfirmationDialog
        dialog = ConfirmationDialog(
            self,
            "Help Contents",
            "System Evidence Aggregator (SEA) Help\n\nThis application allows you to collect and analyze digital evidence from Linux systems.\n\nKey features:\n- File system artifact collection\n- Network traffic capture\n- System information collection\n\nFor more information, please refer to the documentation.",
            confirm_text="OK",
            cancel_text=""
        )
        dialog.exec_()
    
    def update_menu_state(self):
        """
        Update menu item states based on application state.
        """
        if hasattr(self, 'menu_manager'):
            collection_state = self.app_state.get_state('collection_state')
            is_collection_running = collection_state == 'running'
            self.menu_manager.update_menu_state(is_collection_running)
    
    def connect_signals(self):
        """
        Connect signals and slots.
        """
        # Connect footer buttons
        self.footer.start_clicked.connect(self.start_collection)
        self.footer.cancel_clicked.connect(self.cancel_collection)
        self.footer.exit_clicked.connect(self.confirm_exit)
    
    def keyPressEvent(self, event):
        """
        Handle key press events, especially ESC key for exit.
        
        Args:
            event: Key press event object.
        """
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)
    
    def closeEvent(self, event):
        """
        Handle window close event (X button).
        
        Args:
            event: Close event object.
        """
        if self.exit_behavior.handle_close_event(event):
            event.accept()
        else:
            event.ignore()
    
    def start_collection(self):
        """
        Start the unified collection process using the UnifiedCollectionManager.
        """
        try:
            # Update application state
            self.app_state.set_collection_state('preparing')
            
            # Validate configuration before starting
            if not self.config_manager.validate_config():
                self.error_manager.handle_error(
                    'collection', "Invalid configuration. Please check your settings."
                )
                return
            
            # Start collection using behavior manager
            self.collection_behavior.start_collection()
            
            # Update state to running
            self.app_state.set_collection_state('running')
            
        except Exception as e:
            self.error_manager.handle_error(
                'critical', f"Failed to start collection: {str(e)}"
            )
            self.app_state.set_collection_state('failed')
    

    
    def confirm_exit(self):
        """
        Show a confirmation dialog before exiting the application.
        """
        self.exit_behavior.request_exit()
    
    def cancel_collection(self):
        """
        Cancel the ongoing collection process.
        """
        self.collection_behavior.stop_collection()
    
    @pyqtSlot(str)
    def update_status(self, message):
        """
        Update the status message.
        
        Args:
            message: Status message to display.
        """
        self.content_area.update_status(message)
    
    @pyqtSlot(int)
    def update_progress(self, value):
        """
        Update the progress bar.
        
        Args:
            value: Progress value (0-100).
        """
        self.content_area.update_progress(value)
    
    @pyqtSlot(str, int)
    def update_status_with_progress(self, message, progress):
        """
        Update status with both message and progress (for unified collection manager).
        
        Args:
            message: Status message to display.
            progress: Progress value (0-100).
        """
        self.content_area.update_status(message)
        self.content_area.update_progress(progress)
    
    @pyqtSlot(str, str)
    def handle_task_started(self, task_type, task_name):
        """
        Handle when a collection task starts.
        
        Args:
            task_type: Type of the task (artifacts, etc.)
            task_name: Human-readable name of the task.
        """
        self.update_status(f"Starting {task_name}...")
    
    @pyqtSlot(str, str)
    def handle_task_completed(self, task_type, task_name):
        """
        Handle when a collection task completes.
        
        Args:
            task_type: Type of the task (artifacts, etc.)
            task_name: Human-readable name of the task.
        """
        # Task completion now handled by collection_behavior
    
    @pyqtSlot(str, str, str)
    def handle_task_failed(self, task_type, task_name, error_message):
        """
        Handle when a collection task fails.
        
        Args:
            task_type: Type of the task (artifacts, etc.)
            task_name: Human-readable name of the task.
            error_message: Error message from the failed task.
        """
        self.update_status(f"{task_name} failed: {error_message}")
        
        # Task failure now handled by collection_behavior
    
    @pyqtSlot(dict)
    def handle_all_complete(self, results_summary):
        """
        Handle when all collection tasks are complete.
        Note: This method is kept for backward compatibility with direct UnifiedCollectionManager usage.
        New code should use CollectionBehavior instead.
        
        Args:
            results_summary: Dictionary containing results summary.
        """
        try:
            # Update application state
            self.app_state.set_collection_state('completed')
            
            # Update UI state
            self.footer.set_collection_in_progress(False)
            
            # Show completion dialog using new modular approach
            dialog = CompletionDialog(self, results_summary)
            dialog.show_and_handle()
            
            # Check if should auto-exit
            completed_count = results_summary.get('completed_tasks', 0)
            total_count = results_summary.get('total_tasks', 0)
            
            if completed_count == total_count and total_count > 0:
                # Auto-exit after completion dialog is closed
                self.exit_behavior.auto_exit_after_completion()
                
        except Exception as e:
            self.error_manager.handle_error(
                'critical', f"Failed to handle collection completion: {str(e)}"
            )
            self.app_state.set_collection_state('failed')
    
    # Legacy signal handlers removed - now using UnifiedCollectionManager signals
    
    def stop_collection(self):
        """
        Stop the collection process.
        Note: This method is kept for backward compatibility.
        New code should use CollectionBehavior.stop_collection() instead.
        """
        self.collection_behavior.stop_collection()
    
    # Collection completion is now handled by CollectionBehavior
    
    @pyqtSlot(str)
    def collection_error(self, error_message):
        """
        Handle collection errors.
        
        Args:
            error_message: Error message to display.
        """
        # Use the error manager to handle the error
        self.error_manager.handle_error('collection', error_message)
        
        # Update application state
        self.app_state.set_collection_state('failed')
        
        # Update UI state
        self.footer.set_collection_in_progress(False)
        self.update_status(f"Error: {error_message}")
    
    @pyqtSlot(str, str, str)
    def handle_error(self, error_type, title, message):
        """
        Handle errors from the error manager.
        
        Args:
            error_type: Type of error (collection, file, network, etc.)
            title: Error dialog title
            message: Error message
        """
        self.update_status(f"Error: {message}")
        if self.collection_manager and self.collection_manager.is_running:
            self.footer.set_collection_in_progress(False)
    
    @pyqtSlot()
    def handle_config_change(self):
        """
        Handle configuration changes from the config manager.
        """
        # Update application state when config changes
        self.app_state.set_state('config_modified', True)
    
    @pyqtSlot(str, object)
    def handle_state_change(self, state_name, state_value):
        """
        Handle state changes from the application state manager.
        
        Args:
            state_name: Name of the state that changed
            state_value: New state value
        """
        # Update UI based on state changes
        if state_name == 'collection_state':
            if state_value == 'running':
                self.footer.set_collection_in_progress(True)
            elif state_value in ['completed', 'failed', 'cancelled']:
                self.footer.set_collection_in_progress(False)
            
            # Update menu state when collection state changes
            self.update_menu_state()