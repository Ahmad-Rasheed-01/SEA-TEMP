from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, 
    QPushButton, QTextEdit, QFrame, QDesktopWidget
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPixmap
from .base_dialog import BaseDialog
from ..styling.theme import StyleManager


class BaseProgressDialog(QDialog):
    """
    Base class for progress dialogs with consistent styling similar to BaseDialog.
    """
    
    def __init__(self, parent=None, title="Progress", message="Processing..."):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self._setup_base_styling()
        self._center_on_screen()
    
    def _setup_base_styling(self):
        """Apply consistent styling using centralized theme."""
        StyleManager.apply_dialog_style(self)
    
    def _center_on_screen(self):
        """Center the dialog on the screen."""
        # Show the dialog first to get accurate size
        self.show()
        
        # Get screen geometry
        desktop = QDesktopWidget().availableGeometry()
        
        # Calculate center position
        x = (desktop.width() - self.width()) // 2
        y = (desktop.height() - self.height()) // 2
        
        # Move to center
        self.move(x, y)


class ProgressDialog(BaseProgressDialog):
    """
    A dialog for displaying progress of long-running operations.
    """
    
    # Signals
    cancel_requested = pyqtSignal()
    
    def __init__(self, title="Progress", message="Processing...", parent=None):
        """
        Initialize the progress dialog.
        
        Args:
            title: Dialog title.
            message: Initial progress message.
            parent: Parent widget.
        """
        super().__init__(parent, title, message)
        self.initial_message = message
        self.is_cancellable = True
        self.auto_close = False
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        self.setFixedSize(450, 220)
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(25, 25, 25, 25)
        
        # Message label
        self.message_label = QLabel(self.initial_message)
        font = QFont()
        font.setPointSize(11)
        self.message_label.setFont(font)
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(25)
        StyleManager.apply_progress_bar_style(self.progress_bar)
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("Initializing...")
        font = QFont()
        font.setPointSize(10)
        font.setItalic(True)
        self.status_label.setFont(font)
        StyleManager.apply_status_label_style(self.status_label, 'normal')
        layout.addWidget(self.status_label)
        
        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        # Cancel button
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setFixedWidth(100)
        self.cancel_button.clicked.connect(self.cancel_requested.emit)
        StyleManager.apply_button_style(self.cancel_button, 'secondary')
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
    

    
    def set_progress(self, value, message=None):
        """
        Update the progress value and optional message.
        
        Args:
            value: Progress value (0-100).
            message: Optional progress message.
        """
        self.progress_bar.setValue(int(value))
        if message:
            self.message_label.setText(message)
    
    def set_status(self, status):
        """
        Update the status text.
        
        Args:
            status: Status message.
        """
        self.status_label.setText(status)
    
    def set_indeterminate(self, indeterminate=True):
        """
        Set the progress bar to indeterminate mode.
        
        Args:
            indeterminate: True for indeterminate mode, False for normal.
        """
        if indeterminate:
            self.progress_bar.setMinimum(0)
            self.progress_bar.setMaximum(0)
        else:
            self.progress_bar.setMinimum(0)
            self.progress_bar.setMaximum(100)
    
    def set_cancellable(self, cancellable):
        """
        Set whether the operation can be cancelled.
        
        Args:
            cancellable: True if operation can be cancelled.
        """
        self.is_cancellable = cancellable
        self.cancel_button.setVisible(cancellable)
    
    def set_auto_close(self, auto_close):
        """
        Set whether the dialog should auto-close on completion.
        
        Args:
            auto_close: True to auto-close on completion.
        """
        self.auto_close = auto_close
    
    def complete(self, message="Completed successfully!"):
        """
        Mark the operation as complete.
        
        Args:
            message: Completion message.
        """
        self.progress_bar.setValue(100)
        self.message_label.setText(message)
        self.status_label.setText("Complete")
        self.cancel_button.setText("Close")
        self.cancel_button.clicked.disconnect()
        self.cancel_button.clicked.connect(self.accept)
        
        if self.auto_close:
            QTimer.singleShot(2000, self.accept)  # Auto-close after 2 seconds
    
    def error(self, message="An error occurred!"):
        """
        Mark the operation as failed.
        
        Args:
            message: Error message.
        """
        self.message_label.setText(message)
        self.status_label.setText("Error")
        StyleManager.apply_status_label_style(self.status_label, 'error')
        self.cancel_button.setText("Close")
        self.cancel_button.clicked.disconnect()
        self.cancel_button.clicked.connect(self.accept)
    
    def closeEvent(self, event):
        """
        Handle close event.
        
        Args:
            event: Close event.
        """
        if self.is_cancellable and self.cancel_button.text() == "Cancel":
            self.cancel_requested.emit()
        event.accept()


class CollectionProgressDialog(ProgressDialog):
    """
    Specialized progress dialog for collection operations.
    """
    
    def __init__(self, parent=None):
        super().__init__(
            title="Collection Progress",
            message="Starting collection process...",
            parent=parent
        )
        self.setup_collection_ui()
    
    def setup_collection_ui(self):
        """
        Set up collection-specific UI elements.
        """
        # Add a details section
        layout = self.layout()
        
        # Details frame
        details_frame = QFrame()
        details_frame.setFrameStyle(QFrame.StyledPanel)
        details_frame.setMaximumHeight(80)
        
        details_layout = QVBoxLayout(details_frame)
        details_layout.setContentsMargins(10, 5, 10, 5)
        
        # Current task label
        self.current_task_label = QLabel("Current task: Initializing...")
        font = QFont()
        font.setPointSize(8)
        self.current_task_label.setFont(font)
        details_layout.addWidget(self.current_task_label)
        
        # Tasks completed label
        self.tasks_completed_label = QLabel("Tasks completed: 0/0")
        font = QFont()
        font.setPointSize(8)
        self.tasks_completed_label.setFont(font)
        details_layout.addWidget(self.tasks_completed_label)
        
        # Insert before button layout
        layout.insertWidget(layout.count() - 1, details_frame)
    
    def update_task_progress(self, current_task, completed_tasks, total_tasks):
        """
        Update task-specific progress information.
        
        Args:
            current_task: Name of current task.
            completed_tasks: Number of completed tasks.
            total_tasks: Total number of tasks.
        """
        self.current_task_label.setText(f"Current task: {current_task}")
        self.tasks_completed_label.setText(f"Tasks completed: {completed_tasks}/{total_tasks}")
        
        if total_tasks > 0:
            progress = (completed_tasks / total_tasks) * 100
            self.set_progress(progress)