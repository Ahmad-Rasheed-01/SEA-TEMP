from PyQt5.QtWidgets import QProgressBar, QLabel, QVBoxLayout, QWidget
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from ..styling.theme import StyleManager


class ProgressIndicator(QWidget):
    """
    A combined progress indicator with status text and progress bar.
    """
    
    # Signals
    progress_changed = pyqtSignal(int)
    status_changed = pyqtSignal(str)
    
    def __init__(self, parent=None):
        """
        Initialize the progress indicator.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignLeft)
        font = QFont()
        font.setPointSize(9)
        self.status_label.setFont(font)
        layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        layout.addWidget(self.progress_bar)
    
    def update_status(self, message):
        """
        Update the status message.
        
        Args:
            message: Status message to display.
        """
        self.status_label.setText(message)
        self.status_changed.emit(message)
    
    def update_progress(self, value):
        """
        Update the progress value.
        
        Args:
            value: Progress value (0-100).
        """
        self.progress_bar.setValue(value)
        self.progress_changed.emit(value)
    
    def update_status_and_progress(self, message, progress):
        """
        Update both status and progress.
        
        Args:
            message: Status message to display.
            progress: Progress value (0-100).
        """
        self.update_status(message)
        self.update_progress(progress)
    
    def reset(self):
        """
        Reset the progress indicator to initial state.
        """
        self.update_status("Ready")
        self.update_progress(0)
    
    def set_indeterminate(self, enabled=True):
        """
        Set the progress bar to indeterminate mode.
        
        Args:
            enabled: True for indeterminate mode, False for normal mode.
        """
        if enabled:
            self.progress_bar.setMinimum(0)
            self.progress_bar.setMaximum(0)
        else:
            self.progress_bar.setMinimum(0)
            self.progress_bar.setMaximum(100)
    
    def get_current_status(self):
        """
        Get the current status message.
        
        Returns:
            str: Current status message.
        """
        return self.status_label.text()
    
    def get_current_progress(self):
        """
        Get the current progress value.
        
        Returns:
            int: Current progress value.
        """
        return self.progress_bar.value()


class SimpleProgressBar(QProgressBar):
    """
    A simplified progress bar with enhanced styling.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the simple progress bar.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setup_styling()
    
    def setup_styling(self):
        """
        Set up the progress bar styling.
        """
        self.setMinimum(0)
        self.setMaximum(100)
        self.setValue(0)
        self.setTextVisible(True)
        
        # Apply custom styling using centralized theme
        StyleManager.apply_progress_bar_style(self, 'success')


class StatusLabel(QLabel):
    """
    A specialized label for displaying status messages.
    """
    
    def __init__(self, initial_text="Ready", parent=None):
        """
        Initialize the status label.
        
        Args:
            initial_text: Initial text to display.
            parent: Parent widget.
        """
        super().__init__(initial_text, parent)
        self.setup_styling()
    
    def setup_styling(self):
        """
        Set up the label styling.
        """
        self.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        font = QFont()
        font.setPointSize(9)
        self.setFont(font)
        
        # Apply custom styling using centralized theme
        StyleManager.apply_status_label_style(self, 'normal')
    
    def set_status_type(self, status_type):
        """
        Set the status type for different styling.
        
        Args:
            status_type: Type of status ('normal', 'success', 'warning', 'error').
        """
        colors = {
            'normal': '#333',
            'success': '#4CAF50',
            'warning': '#FF9800',
            'error': '#F44336'
        }
        
        # Use centralized theme for status styling
        StyleManager.apply_status_label_style(self, status_type)