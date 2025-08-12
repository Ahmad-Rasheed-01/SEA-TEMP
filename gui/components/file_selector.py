from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLineEdit, QPushButton, 
    QFileDialog, QLabel, QCheckBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import os


class FileSelector(QWidget):
    """
    A widget for selecting files or directories with a text field and browse button.
    """
    
    # Signals
    path_changed = pyqtSignal(str)
    path_selected = pyqtSignal(str)
    
    def __init__(self, label_text="Select Path:", mode="directory", parent=None):
        """
        Initialize the file selector.
        
        Args:
            label_text: Label text to display.
            mode: Selection mode ('file', 'directory', 'files').
            parent: Parent widget.
        """
        super().__init__(parent)
        self.mode = mode
        self.label_text = label_text
        self.file_filter = "All Files (*.*)"
        self.setup_ui()
    
    def setup_ui(self):
        """
        Set up the user interface.
        """
        # Transparent input styling to blend with surroundings
        input_style = """
            QLineEdit {
                background: transparent;
                border: 1px solid rgba(255, 255, 255, 0.05);
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 13px;
                color: #ffffff;
                selection-background-color: #0078d4;
                min-height: 16px;
                max-height: 32px;
            }
            QLineEdit:hover {
                border-color: rgba(0, 120, 212, 0.3);
                background: rgba(255, 255, 255, 0.02);
            }
            QLineEdit:focus {
                border-color: #0078d4;
                background: rgba(255, 255, 255, 0.05);
            }
        """
        
        # Button styling - consistent with dialogs
        button_style = """
            QPushButton {
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 500;
                min-width: 80px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a4a4a, stop:1 #3a3a3a);
                color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 6px;
            }
            QPushButton:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0078d4, stop:1 #106ebe);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #106ebe, stop:1 #0078d4);
            }
        """
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Label
        if self.label_text:
            self.label = QLabel(self.label_text)
            font = QFont()
            font.setPointSize(9)
            font.setBold(True)
            self.label.setFont(font)
            layout.addWidget(self.label)
        
        # Path selection row
        path_layout = QHBoxLayout()
        path_layout.setContentsMargins(0, 0, 0, 0)
        path_layout.setSpacing(5)
        
        # Path input field
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText(f"Select {self.mode}...")
        self.path_input.setStyleSheet(input_style)
        self.path_input.textChanged.connect(self.path_changed.emit)
        path_layout.addWidget(self.path_input)
        
        # Browse button
        self.browse_button = QPushButton("Browse")
        self.browse_button.setFixedWidth(80)
        self.browse_button.setStyleSheet(button_style)
        self.browse_button.clicked.connect(self.browse_path)
        path_layout.addWidget(self.browse_button)
        
        layout.addLayout(path_layout)
    
    def browse_path(self):
        """
        Open a file/directory browser dialog.
        """
        current_path = self.path_input.text() or os.path.expanduser("~")
        
        if self.mode == "directory":
            path = QFileDialog.getExistingDirectory(
                self, f"Select {self.label_text}", current_path
            )
        elif self.mode == "file":
            path, _ = QFileDialog.getOpenFileName(
                self, f"Select {self.label_text}", current_path, self.file_filter
            )
        elif self.mode == "files":
            paths, _ = QFileDialog.getOpenFileNames(
                self, f"Select {self.label_text}", current_path, self.file_filter
            )
            path = ";".join(paths) if paths else ""
        else:
            return
        
        if path:
            self.set_path(path)
            self.path_selected.emit(path)
    
    def set_path(self, path):
        """
        Set the selected path.
        
        Args:
            path: Path to set.
        """
        self.path_input.setText(path)
    
    def get_path(self):
        """
        Get the current path.
        
        Returns:
            str: Current path.
        """
        return self.path_input.text().strip()
    
    def set_file_filter(self, file_filter):
        """
        Set the file filter for file selection.
        
        Args:
            file_filter: File filter string (e.g., "Text Files (*.txt)").
        """
        self.file_filter = file_filter
    
    def set_placeholder(self, placeholder):
        """
        Set the placeholder text for the input field.
        
        Args:
            placeholder: Placeholder text.
        """
        self.path_input.setPlaceholderText(placeholder)
    
    def is_valid_path(self):
        """
        Check if the current path is valid.
        
        Returns:
            bool: True if path is valid, False otherwise.
        """
        path = self.get_path()
        if not path:
            return False
        
        if self.mode == "directory":
            return os.path.isdir(path)
        elif self.mode in ["file", "files"]:
            if self.mode == "files" and ";" in path:
                paths = path.split(";")
                return all(os.path.isfile(p.strip()) for p in paths if p.strip())
            else:
                return os.path.isfile(path)
        
        return False
    
    def clear(self):
        """
        Clear the selected path.
        """
        self.path_input.clear()


class DirectorySelector(FileSelector):
    """
    Specialized file selector for directories only.
    """
    
    def __init__(self, label_text="Select Directory:", parent=None):
        super().__init__(label_text, "directory", parent)


class FilePathSelector(FileSelector):
    """
    Specialized file selector for single files.
    """
    
    def __init__(self, label_text="Select File:", file_filter="All Files (*.*)", parent=None):
        super().__init__(label_text, "file", parent)
        self.set_file_filter(file_filter)


class MultiFileSelector(FileSelector):
    """
    Specialized file selector for multiple files.
    """
    
    def __init__(self, label_text="Select Files:", file_filter="All Files (*.*)", parent=None):
        super().__init__(label_text, "files", parent)
        self.set_file_filter(file_filter)


class OutputPathSelector(QWidget):
    """
    A specialized selector for output paths with validation and options.
    """
    
    # Signals
    path_changed = pyqtSignal(str)
    create_directory_changed = pyqtSignal(bool)
    
    def __init__(self, parent=None):
        """
        Initialize the output path selector.
        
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
        
        # Directory selector
        self.directory_selector = DirectorySelector("Output Directory:")
        self.directory_selector.path_changed.connect(self.path_changed.emit)
        layout.addWidget(self.directory_selector)
        
        # Options
        self.create_dir_checkbox = QCheckBox("Create directory if it doesn't exist")
        self.create_dir_checkbox.setChecked(True)
        self.create_dir_checkbox.toggled.connect(self.create_directory_changed.emit)
        layout.addWidget(self.create_dir_checkbox)
    
    def get_output_path(self):
        """
        Get the selected output path.
        
        Returns:
            str: Selected output path.
        """
        return self.directory_selector.get_path()
    
    def set_output_path(self, path):
        """
        Set the output path.
        
        Args:
            path: Path to set.
        """
        self.directory_selector.set_path(path)
    
    def should_create_directory(self):
        """
        Check if directory should be created if it doesn't exist.
        
        Returns:
            bool: True if directory should be created.
        """
        return self.create_dir_checkbox.isChecked()
    
    def is_valid_output_path(self):
        """
        Check if the output path is valid.
        
        Returns:
            bool: True if path is valid or can be created.
        """
        path = self.get_output_path()
        if not path:
            return False
        
        if os.path.exists(path):
            return os.path.isdir(path) and os.access(path, os.W_OK)
        
        if self.should_create_directory():
            parent_dir = os.path.dirname(path)
            return os.path.exists(parent_dir) and os.access(parent_dir, os.W_OK)
        
        return False