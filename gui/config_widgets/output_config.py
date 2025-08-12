from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QLineEdit, QPushButton, QFileDialog
)
from PyQt5.QtCore import Qt
from ..components.base_config_widget import BaseConfigWidget
import os


class OutputConfig(BaseConfigWidget):
    """
    Widget for configuring output settings.
    """
    
    def __init__(self, parent=None):
        """
        Initialize the output configuration widget.
        
        Args:
            parent: Parent widget.
        """
        super().__init__(parent)
    
    def create_content(self):
        """
        Create the output configuration content using BaseConfigWidget pattern.
        """
        # Apply clean background styling to the main widget
        self.setStyleSheet("""
            OutputConfig {
                background: rgba(0, 0, 0, 0.1);
                color: #ffffff;
            }
        """)
        
        # Modern input styling - consistent with security focus button
        input_style = """
            QLineEdit {
                padding: 6px 12px;
                font-size: 12px;
                font-weight: 500;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3a3a3a, stop:1 #2d2d2d);
                color: #ffffff;
                border: 2px solid #4a4a4a;
                border-radius: 6px;
                selection-background-color: #0078d4;
            }
            QLineEdit:hover {
                border: 2px solid #0078d4;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
            }
            QLineEdit:focus {
                border: 2px solid #106ebe;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #404040, stop:1 #333333);
                outline: none;
            }
        """
        
        # Button styling - consistent with security focus button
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
        
        # Create output path group
        group_box, group_layout = self.create_group_box("Output Configuration")
        
        # Output path selection
        path_layout = QHBoxLayout()
        
        path_label = QLabel("Output Path:")
        path_label.setStyleSheet("""
            QLabel {
                background: transparent;
                color: #ffffff;
                font-size: 13px;
                font-weight: 500;
                padding: 8px 4px;
                border: none;
            }
        """)
        path_layout.addWidget(path_label)
        
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select output directory...")
        self.path_edit.setStyleSheet(input_style)
        self.path_edit.textChanged.connect(lambda: self.config_changed.emit(self.get_config()))
        path_layout.addWidget(self.path_edit)
        
        self.browse_button = QPushButton("Browse...")
        self.browse_button.setStyleSheet(button_style)
        self.browse_button.clicked.connect(self.browse_output_path)
        path_layout.addWidget(self.browse_button)
        
        group_layout.addLayout(path_layout)
        
        # Add description with modern styling
        description = QLabel(
            "Select a directory where the collection results will be saved. "
            "The results will be saved as a JSON file with a timestamp."
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignLeft)
        description.setStyleSheet("""
            QLabel {
                font-size: 11px;
                color: #ffffff;
                padding: 8px 4px;
                background: transparent;
                border: none;
            }
        """)
        group_layout.addWidget(description)
        
        # Add the group box to the main layout
        self.main_layout.addWidget(group_box)
        
        # Add a spacer at the bottom
        self.main_layout.addStretch()
    
    def browse_output_path(self):
        """
        Open a file dialog to select an output directory.
        """
        # Use current working directory as starting point for consistency
        current_dir = self.path_edit.text() or os.getcwd()
        directory = QFileDialog.getExistingDirectory(
            self, "Select Output Directory", current_dir,
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        
        if directory:
            self.path_edit.setText(directory)
            self.config_changed.emit(self.get_config())
    
    def get_config(self):
        """
        Get current configuration as a dictionary.
        
        Returns:
            dict: Current output configuration.
        """
        return {
            'output_path': self.get_output_path()
        }
    
    def get_output_path(self):
        """
        Get the selected output path.
        
        Returns:
            str: Output path or empty string if not set.
        """
        return self.path_edit.text().strip()
    
    def set_output_path(self, path):
        """
        Set the output path.
        
        Args:
            path: Output path to set.
        """
        if path and os.path.isdir(path):
            self.path_edit.setText(path)